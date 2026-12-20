import json
from types import SimpleNamespace

import pytest

from dnd_rag.generation import Generator, check_answer, select_context


def chunk():
    return {
        "chunk_id": "srd:1",
        "version": "2024",
        "section_path": ["Shield"],
        "text": "You take no damage from Magic Missile.",
    }


def test_context_rejects_foreign_version():
    with pytest.raises(ValueError, match="чужая версия"):
        select_context([{"chunk": chunk()}], "2014", 10000)


def test_invented_citation_is_invalid():
    answer = {"status": "answered", "answer": "Ответ", "citations": ["invented"]}
    assert "unknown_citation" in check_answer(answer, [chunk()], "dense")


def test_no_context_generates_with_empty_documents_and_no_reference_answer(monkeypatch):
    captured = {}

    def create(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=json.dumps(
                            {"status": "answered", "answer": "Ответ по памяти", "citations": []}
                        )
                    ),
                    finish_reason="stop",
                )
            ],
            model="fixed-model",
            usage=None,
            id="test-response",
        )

    generator = Generator.__new__(Generator)
    generator.cfg = {
        "max_context_chars": 1000,
        "temperature": 0.2,
        "max_tokens": 100,
        "reasoning_enabled": False,
    }
    generator.model = "fixed-model"
    generator.calls = 0
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(generator, "client", client, raising=False)
    result = generator.answer("Вопрос", "2024", [], "no_context", 42)
    payload = json.loads(captured["messages"][1]["content"])
    assert payload == {
        "mode": "no_context",
        "rules_version": "2024",
        "question": "Вопрос",
        "documents": [],
    }
    assert result["api_called"] is True
    assert result["actual_model"] == "fixed-model"


def test_empty_rag_context_refuses_without_api_call():
    generator = Generator.__new__(Generator)
    generator.cfg = {"max_context_chars": 1000}
    generator.model = "fixed-model"
    result = generator.answer("Вопрос", "2014", [], "bm25", 42)
    assert result["status"] == "insufficient_evidence"
    assert result["api_called"] is False
