from types import SimpleNamespace

import httpx
import pytest
from openai import APIStatusError

from dnd_rag import cli
from dnd_rag.config import Settings
from dnd_rag.storage import read_jsonl


def test_provider_error_is_reported_without_dumping_response_body(monkeypatch, tmp_path, capsys):
    response = httpx.Response(402, request=httpx.Request("POST", "https://example.com"))

    def fail(*args):
        raise APIStatusError(
            "private provider message",
            response=response,
            body={"type": "budget_exceeded", "message": "private provider message"},
        )

    monkeypatch.setattr(cli, "load_settings", lambda path: Settings(tmp_path, {}))
    monkeypatch.setattr(cli, "run_evaluation", fail)
    monkeypatch.setattr("sys.argv", ["dnd-rag", "evaluate", "--output", "unused.jsonl"])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 3
    message = capsys.readouterr().err
    assert "402" in message and "budget_exceeded" in message
    assert "private provider message" not in message


@pytest.mark.parametrize(("max_calls", "expected_calls"), [(1, 0), (2, 2)])
def test_translation_uses_only_original_question_and_respects_call_limit(
    monkeypatch, tmp_path, max_calls, expected_calls
):
    from dnd_rag import generation

    class FakeGenerator:
        model = "fixed-model"
        calls = 0

        def translate(self, question, seed):
            assert question == "Исходный вопрос"
            self.calls += 1
            return {"query": "Actual model translation", "format_valid": True, "usage": {}}

        def answer(self, question, version, hits, method, seed):
            assert question == "Исходный вопрос"
            self.calls += 1
            return {"status": "insufficient_evidence", "context": [], "usage": {}}

    class FakeRetriever:
        def __init__(self):
            self.manifest = {}

        def timed_search(self, query, version, method, top_k):
            assert query == "Actual model translation"
            assert method == "bm25"
            return [], 0.0

    client = FakeGenerator()
    # Тест лимита вызовов не требует установки моделей и их библиотек.
    monkeypatch.setattr(cli, "package_version", lambda name: "test")
    monkeypatch.setattr(generation, "Generator", lambda settings: client)
    monkeypatch.setattr(cli, "Retriever", lambda settings: FakeRetriever())
    q = {
        "id": "q",
        "split": "dev",
        "version": "2014",
        "answerable": False,
        "question_ru": "Исходный вопрос",
        "question_en": "Hidden evaluation translation",
    }
    monkeypatch.setattr(cli, "load_questions", lambda path: [q])
    monkeypatch.setattr(cli, "validate_questions", lambda *args: None)
    (tmp_path / "cases.jsonl").write_text("{}\n")
    (tmp_path / "sections.jsonl").write_text("")
    settings = Settings(
        tmp_path,
        {
            "evaluation": {"questions": "cases.jsonl", "seed": 42},
            "corpus": {"output": "."},
            "retrieval": {"top_k": 5},
        },
    )
    args = SimpleNamespace(
        split="dev",
        limit=None,
        generate=True,
        seeds=None,
        methods=["translated_bm25"],
        languages=["ru"],
        output=tmp_path / "result.jsonl",
        resume=False,
        max_calls=max_calls,
    )
    cli.run_evaluation(settings, args)
    assert client.calls == expected_calls
    rows = read_jsonl(args.output)
    assert len(rows) == (1 if expected_calls else 0)
    if rows:
        assert rows[0]["search_query"] == "Actual model translation"
