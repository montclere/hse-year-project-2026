import httpx
import pytest
from openai import APITimeoutError

from alembic import command
from dnd_rag.generation import Generator

QUESTION = {"question": "Как работает Контрзаклинание?", "version": "2024"}


def test_info_health_and_docs(client):
    info = client.get("/info")
    assert info.status_code == 200
    assert info.json()["description"].strip()
    assert info.json()["versions"] == ["2014", "2024"]
    assert info.json()["model"] == "test-model"
    assert client.get("/health").json() == {"status": "ready"}
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert paths["/forward"]["post"]["security"]
    assert "security" not in paths["/info"]["get"]


def test_missing_table_prevents_paid_request(authorized, database, monkeypatch):
    monkeypatch.setattr(Generator, "_complete", lambda *args: pytest.fail("Запрос к модели"))
    command.downgrade(database, "base")
    assert authorized.get("/health").status_code == 503
    assert authorized.post("/forward", json=QUESTION).status_code == 503
    command.upgrade(database, "head")
    assert authorized.get("/health").status_code == 200


@pytest.mark.parametrize("changes", [{"question": "  "}, {"version": "2020"}, {"seed": 1}])
def test_bad_input(authorized, changes):
    assert authorized.post("/forward", json=QUESTION | changes).status_code == 422
    assert authorized.get("/history").json() == []


def test_forward_sources_and_history(authorized):
    response = authorized.post("/forward", json=QUESTION)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered"
    assert body["answer"] == "Ответ"
    assert body["duration_ms"] >= 0
    assert "context" not in body
    (source,) = body["sources"]
    assert source["chunk_id"] == "2024:1"
    assert source["pages"] == [13]
    assert "source_path" not in source
    assert authorized.get("/history").json() == [body]


def test_empty_context(authorized):
    response = authorized.post("/forward", json=QUESTION | {"question": "Нет правила"})
    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_evidence"
    assert response.json()["sources"] == []


def test_timeout_is_recorded_without_provider_details(authorized, monkeypatch):
    def timeout(*args):
        raise APITimeoutError(request=httpx.Request("POST", "https://example.org/private"))

    monkeypatch.setattr(Generator, "_complete", timeout)
    response = authorized.post("/forward", json=QUESTION)
    assert response.status_code == 504
    assert "private" not in response.text
    assert authorized.get("/stats").json()["errors"] == 1
    (row,) = authorized.get("/history").json()
    assert row["answer"] is None and row["status"] == "error"


def test_invalid_citation_never_reaches_user(authorized, monkeypatch):
    def wrong_answer(*args):
        return {"format_errors": ["unknown_citation"], "answer": "Неверная цитата"}

    monkeypatch.setattr(Generator, "answer", wrong_answer)
    assert authorized.post("/forward", json=QUESTION).status_code == 502
    assert authorized.get("/history").json()[0]["sources"] == []


def test_incomplete_provider_response(authorized, monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(Generator, "_complete", lambda *args: (SimpleNamespace(choices=[]), 0.1))
    assert authorized.post("/forward", json=QUESTION).status_code == 502
    assert authorized.get("/stats").json()["errors"] == 1
