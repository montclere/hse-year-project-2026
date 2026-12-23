import pytest
from fastapi.testclient import TestClient

from dnd_rag.statistics import summarize


def test_filter_before_pagination(authorized):
    expected = []
    for i, version in enumerate(["2014", "2024"] * 4):
        body = {"question": f"Вопрос {i}", "version": version}
        response = authorized.post("/forward", json=body)
        assert response.status_code == 200
        if version == "2014":
            expected.append(response.json()["id"])

    def page(offset):
        response = authorized.get(f"/history?version=2014&limit=2&offset={offset}")
        assert response.status_code == 200
        return [row["id"] for row in response.json()]

    expected.reverse()
    assert page(0) == expected[:2]
    assert page(2) == expected[2:]
    assert page(4) == []


@pytest.mark.parametrize("query", ["limit=0", "limit=-1", "limit=101", "offset=-1"])
def test_invalid_page(authorized, query):
    assert authorized.get(f"/history?{query}").status_code == 422


def test_history_and_protected_delete_survive_restart(app_factory):
    with TestClient(app_factory()) as client:
        login = {"username": "admin", "password": "example-password"}
        token = client.post("/auth/token", json=login).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        body = {"question": "Вопрос", "version": "2024"}
        response = client.post("/forward", headers=headers, json=body)
        assert response.status_code == 200
        assert client.delete("/history").status_code == 401
        assert client.delete("/history", headers={"Authorization": "Bearer bad"}).status_code == 401

    with TestClient(app_factory()) as client:
        assert client.get("/history", headers=headers).json() == [response.json()]
        assert client.delete("/history", headers=headers).status_code == 204

    with TestClient(app_factory()) as client:
        assert client.get("/history", headers=headers).json() == []
        assert client.get("/stats", headers=headers).json()["total"] == 0


def test_filters_pagination_and_clear(authorized):
    for version in ("2014", "2024"):
        data = {"question": "Вопрос", "version": version}
        assert authorized.post("/forward", json=data).status_code == 200
    page = authorized.get("/history?offset=1&limit=1").json()
    assert len(page) == 1 and page[0]["version"] == "2014"
    assert page[0]["sources"][0]["line_start"] == 100
    assert authorized.get("/history?version=2014&status=answered").json() == page
    assert authorized.get("/history?status=error").json() == []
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
