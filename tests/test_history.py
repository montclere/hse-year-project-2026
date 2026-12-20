from dnd_rag.statistics import summarize


def test_filters_pagination_and_clear(authorized):
    for version in ("2014", "2024"):
        data = {"question": "Вопрос", "version": version}
        assert authorized.post("/forward", json=data).status_code == 200
    page = authorized.get("/history?offset=1&limit=1").json()
    assert len(page) == 1 and page[0]["version"] == "2014"
    assert page[0]["sources"][0]["line_start"] == 100
    assert authorized.get("/history?version=2014&status=answered").json() == page
    assert authorized.get("/history?status=error").json() == []
    assert authorized.get("/history?limit=0").status_code == 422
    assert authorized.get("/stats").json()["by_version"] == {"2014": 1, "2024": 1}
    assert authorized.delete("/history").status_code == 204
    assert authorized.get("/history").json() == []
    stats = authorized.get("/stats").json()
    assert stats["total"] == 0 and stats["p95_ms"] is None


def test_stats_include_refusals_and_errors():
    stats = summarize(
        [
            ("2014", "answered", 100.0),
            ("2024", "insufficient_evidence", 200.0),
            ("2024", "error", 300.0),
        ]
    )
    assert stats.total == 3
    assert stats.answered == stats.errors == stats.insufficient_evidence == 1
    assert stats.mean_ms == stats.p50_ms == 200
    assert stats.p95_ms == 290
    assert stats.p99_ms == 298
