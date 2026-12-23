"""Отдельный запуск с Docker: python -m pytest -v -s tests/compose_smoke.py."""

import os
import subprocess
import tomllib
from pathlib import Path
from secrets import token_hex

import httpx
import pytest
from argon2 import PasswordHasher

ROOT = Path(__file__).resolve().parents[1]
API = "http://127.0.0.1:8000"


@pytest.fixture
def stack(tmp_path, corpus):
    # Подменяем только адрес провайдера в копии конфигурации.
    original = (ROOT / "configs/baseline.toml").read_text(encoding="utf-8")
    url = tomllib.loads(original)["generation"]["base_url"]
    config = tmp_path / "baseline.toml"
    config.write_text(original.replace(url, "http://model:8001/v1"), encoding="utf-8")
    # В контейнере файлы читает пользователь rag с другим UID.
    config.chmod(0o644)
    corpus.chmod(0o755)
    for path in corpus.iterdir():
        path.chmod(0o644)

    password = token_hex(16)
    project = "rag-test-" + token_hex(6)
    env_file = tmp_path / "compose.env"
    env_file.touch()
    env = dict(
        os.environ,
        ADMIN_USERNAME="admin",
        ADMIN_PASSWORD_HASH=PasswordHasher().hash(password),
        JWT_SECRET=token_hex(32),
        POSTGRES_PASSWORD=token_hex(24),
        AITUNNEL_API_KEY="unused",
        AITUNNEL_MODEL="test-model",
        ACCESS_TOKEN_EXPIRE_MINUTES="10",
        TEST_CORPUS=str(corpus),
        TEST_CONFIG=str(config),
    )

    def compose(*args, check=True):
        subprocess.run(
            [
                "docker",
                "compose",
                "--env-file",
                str(env_file),
                "-p",
                project,
                "-f",
                "compose.yaml",
                "-f",
                "tests/compose.yaml",
                *args,
            ],
            cwd=ROOT,
            env=env,
            check=check,
        )

    def start(*args):
        compose("up", "--wait", "--wait-timeout", "120", *args)

    def restart():
        compose("down")
        start()

    try:
        start("--build")
        compose("exec", "-T", "api", "sh", "-c", 'test "$(id -u)" != 0')
        compose("exec", "-T", "api", "alembic", "check")
        yield password, restart
    finally:
        compose("logs", "--tail", "60", check=False)
        # Только уникальный тестовый проект и его том PostgreSQL.
        compose("down", "--volumes")


def test_compose_history(stack):
    password, restart = stack
    with httpx.Client(base_url=API, timeout=15, trust_env=False) as api:
        assert api.get("/health").json() == {"status": "ready"}
        assert api.get("/info").json()["model"] == "test-model"
        assert api.get("/docs").status_code == 200
        assert api.get("/history").status_code == 401
        login = api.post("/auth/token", json={"username": "admin", "password": password})
        assert login.status_code == 200
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        question = {"question": "Как работает Контрзаклинание?", "version": "2024"}
        response = api.post("/forward", headers=headers, json=question)
        assert response.status_code == 200
        row = response.json()
        assert row["answer"] == "Ответ" and row["sources"][0]["chunk_id"] == "2024:1"
        assert api.delete("/history").status_code == 401

        restart()
        assert api.get("/history", headers=headers).json() == [row]
        assert api.get("/stats", headers=headers).json()["answered"] == 1
        assert api.delete("/history", headers=headers).status_code == 204

        restart()
        assert api.get("/history", headers=headers).json() == []
        assert api.get("/stats", headers=headers).json()["total"] == 0
