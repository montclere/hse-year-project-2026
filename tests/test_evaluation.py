import pytest

from dnd_rag.evaluation import retrieval_metrics, success, summarize, validate_questions


def question():
    return {
        "id": "q-2014",
        "group_id": "g",
        "split": "dev",
        "category": "simple",
        "version": "2014",
        "answerable": True,
        "query_style": "named",
        "evidence": [
            {"title": "Shield", "quote": "no damage"},
            {"title": "Magic Missile", "quote": "three darts"},
        ],
    }


def test_one_relevant_hit_does_not_mean_complete_evidence():
    q = question()
    hits = [
        {"chunk": {"version": "2014", "section_path": ["Shield"], "text": "You take no damage."}}
    ]
    result = retrieval_metrics(q, hits)
    assert result["hit_at_k"] == 1
    assert result["evidence_recall_at_k"] == 0.5


def test_related_questions_cannot_cross_splits():
    q = question()
    sections = [
        {"version": "2014", "section_path": [e["title"]], "text": e["quote"]} for e in q["evidence"]
    ]
    with pytest.raises(ValueError, match="пересекает"):
        validate_questions([q, {**q, "id": "other", "split": "test"}], sections)


def test_correct_content_with_forged_source_is_not_success():
    row = {
        "question": question(),
        "answer": {"status": "answered", "format_errors": ["unknown_citation"]},
    }
    assert success(row, {"correct": "1", "supported": "1", "version_error": "0"}) == 0


def test_no_final_accuracy_without_human_reviews():
    row = {
        "key": "q",
        "method": "dense",
        "language": "ru",
        "question": question(),
        "answer": {"status": "answered", "format_errors": [], "usage": {}},
    }
    result = summarize([row], {})
    assert result[0]["success_rate"] is None
    assert result[0]["content_accuracy"] is None
