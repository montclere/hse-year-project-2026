"""Статистика всех сохранённых попыток, включая отказы и ошибки."""

from collections import Counter

import numpy as np
from pydantic import BaseModel


class Statistics(BaseModel):
    total: int
    answered: int
    insufficient_evidence: int
    errors: int
    by_version: dict[str, int]
    mean_ms: float | None = None
    p50_ms: float | None = None
    p95_ms: float | None = None
    p99_ms: float | None = None


def summarize(rows: list[tuple[str, str, float]]) -> Statistics:
    versions = Counter(v for v, _, _ in rows)
    statuses = Counter(s for _, s, _ in rows)
    result = Statistics(
        total=len(rows),
        answered=statuses["answered"],
        insufficient_evidence=statuses["insufficient_evidence"],
        errors=statuses["error"],
        by_version={v: versions[v] for v in ("2014", "2024")},
    )
    if rows:
        times = [t for _, _, t in rows]
        result.mean_ms = round(float(np.mean(times)), 2)
        result.p50_ms, result.p95_ms, result.p99_ms = (
            np.percentile(times, [50, 95, 99]).round(2).tolist()
        )
    return result
