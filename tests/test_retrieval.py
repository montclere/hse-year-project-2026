from dnd_rag.config import Settings
from dnd_rag.retrieval import Retriever
from dnd_rag.storage import fingerprint, write_json, write_jsonl


def make_retriever(tmp_path):
    chunks = [
        {
            "chunk_id": f"{version}:1",
            "version": version,
            "section_path": ["Counterspell"],
            "text": version,
            "search_text": "Counterspell "
            + ("constitution " * 20 if version == "2024" else "check"),
        }
        for version in ("2014", "2024")
    ]
    write_jsonl(tmp_path / "chunks.jsonl", chunks)
    write_json(
        tmp_path / "manifest.json",
        {
            "corpus_hash": fingerprint(chunks),
            "embedding_model": "test",
            "embedding_revision": "fixed",
        },
    )
    return Retriever(
        Settings(
            tmp_path,
            {
                "corpus": {"output": "."},
                "retrieval": {"title_weight": 1, "remove_stopwords": False},
            },
        )
    )


def test_version_filter_applies_before_top_k(tmp_path):
    retriever = make_retriever(tmp_path)
    hits = retriever.search("Counterspell constitution", "2014", "bm25", 1)
    assert len(hits) == 1
    assert hits[0]["chunk"]["version"] == "2014"


def test_common_terms_with_negative_bm25_score_are_not_discarded(tmp_path):
    retriever = make_retriever(tmp_path)
    assert retriever.search("Counterspell", "2024", "bm25", 1)
    assert retriever.search("несуществующееслово", "2024", "bm25", 1) == []


def test_changed_chunks_require_rebuild(tmp_path):
    retriever = make_retriever(tmp_path)
    retriever.chunks[0]["text"] = "changed"
    write_jsonl(tmp_path / "chunks.jsonl", retriever.chunks)
    import pytest

    with pytest.raises(ValueError, match="изменён"):
        Retriever(retriever.settings)
