import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from alembic.config import Config
from argon2 import PasswordHasher
from fastapi.testclient import TestClient

from alembic import command
from dnd_rag.api import main
from dnd_rag.config import load_settings
from dnd_rag.generation import Generator
from dnd_rag.storage import fingerprint, write_json, write_jsonl

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def password_hash():
    return PasswordHasher(time_cost=1, memory_cost=8192).hash("example-password")


@pytest.fixture
def database(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    config = Config(str(ROOT / "alembic.ini"))
    command.upgrade(config, "head")
    return config


@pytest.fixture
def corpus(tmp_path):
    directory = tmp_path / "corpus"
    chunks = [
        {
            "chunk_id": f"{version}:1",
            "source_id": f"srd-{version}",
            "source_url": "https://example.org/srd",
            "source_path": "private/path",
            "section_path": ["Spells", "Counterspell"],
            "version": version,
            "pages": [13] if version == "2024" else [],
            "line_start": 100 if version == "2014" else None,
            "text": "Counterspell",
        }
        for version in ("2014", "2024")
    ]
    write_jsonl(directory / "chunks.jsonl", chunks)
    write_json(directory / "manifest.json", {"corpus_hash": fingerprint(chunks)})
    return directory


@pytest.fixture
def app_factory(monkeypatch, database, password_hash, corpus):
    settings = load_settings(ROOT / "configs/baseline.toml")
    settings.raw["corpus"]["output"] = str(corpus)
    monkeypatch.setattr(main, "load_settings", lambda path: settings)
    monkeypatch.setenv("AITUNNEL_API_KEY", "unused")
    monkeypatch.setenv("AITUNNEL_MODEL", "test-model")
    monkeypatch.setenv("ADMIN_USERNAME", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", password_hash)
    monkeypatch.setenv("JWT_SECRET", "test" * 10)
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10")

    def complete(self, system, payload, max_tokens, seed):
        content: dict[str, object]
        if "documents" not in payload:
            term = "unknown" if payload["question"] == "Нет правила" else "Counterspell"
            content = {"query": term}
        else:
            (doc,) = payload["documents"]
            assert doc["version"] == payload["rules_version"]
            content = {"status": "answered", "answer": "Ответ", "citations": [doc["chunk_id"]]}
        message = SimpleNamespace(content=json.dumps(content))
        choice = SimpleNamespace(message=message, finish_reason="stop")
        return SimpleNamespace(choices=[choice], usage=None, model=self.model, id="test"), 0.1

    monkeypatch.setattr(Generator, "_complete", complete)
    return main.create_app


@pytest.fixture
def client(app_factory):
    with TestClient(app_factory()) as api:
        yield api


@pytest.fixture
def authorized(client):
    response = client.post(
        "/auth/token", json={"username": "admin", "password": "example-password"}
    )
    assert response.status_code == 200
    client.headers["Authorization"] = "Bearer " + response.json()["access_token"]
    return client
