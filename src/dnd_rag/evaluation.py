"""Проверка эталонов, метрики поиска и ручная оценка ответов."""

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from .corpus import normalize
from .storage import read_jsonl


def load_questions(path: Path) -> list[dict]:
    questions = []
    for case in read_jsonl(path):
        for version, reference in case["answers"].items():
            questions.append(
                {
                    "id": f"{case['id']}-{version}",
                    "group_id": case["group_id"],
                    "split": case["split"],
                    "category": case["category"],
                    "version": version,
                    "query_style": case["query_style"],
                    "question_ru": case["question_ru"],
                    "question_en": case["question_en"],
                    "answerable": case.get("answerable", True),
                    **reference,
                }
            )
    return questions


def evidence_matches(evidence: dict, chunk: dict, version: str) -> bool:
    return (
        chunk["version"] == version
        and normalize(evidence["title"]) in [normalize(t) for t in chunk["section_path"]]
        and normalize(evidence["quote"]) in normalize(chunk["text"])
    )


def validate_questions(questions: list[dict], sections: list[dict]) -> dict:
    ids, groups, topics = set(), defaultdict(set), defaultdict(set)
    failures = []
    for q in questions:
        if q["id"] in ids:
            failures.append(f"Повтор ID: {q['id']}")
        ids.add(q["id"])
        groups[q["group_id"]].add(q["split"])
        if q["version"] not in {"2014", "2024"} or q["split"] not in {"dev", "test"}:
            failures.append(f"Неверная версия или split: {q['id']}")
        if q["answerable"] and not q["evidence"]:
            failures.append(f"Нет подтверждений: {q['id']}")
        for evidence in q["evidence"]:
            topics[(q["version"], normalize(evidence["title"]))].add(q["split"])
            if not any(evidence_matches(evidence, section, q["version"]) for section in sections):
                failures.append(f"Цитата не найдена в разделе: {q['id']} / {evidence['title']}")
    failures += [
        f"Группа пересекает dev/test: {g}" for g, splits in groups.items() if len(splits) > 1
    ]
    failures += [
        f"Раздел эталонов пересекает dev/test: {t}"
        for t, splits in topics.items()
        if len(splits) > 1
    ]
    if failures:
        raise ValueError("\n".join(failures))
    return {
        "questions": len(questions),
        "by_split": {s: sum(q["split"] == s for q in questions) for s in ("dev", "test")},
        "answerable": sum(q["answerable"] for q in questions),
        "groups": len(groups),
    }


def retrieval_metrics(question: dict, hits: list[dict]) -> dict:
    if not question["answerable"]:
        return {"hit_at_k": None, "evidence_recall_at_k": None, "mrr_at_k": None}
    evidence = question["evidence"]
    found = [
        any(evidence_matches(e, hit["chunk"], question["version"]) for hit in hits)
        for e in evidence
    ]
    rank = next(
        (
            i
            for i, hit in enumerate(hits, 1)
            if any(evidence_matches(e, hit["chunk"], question["version"]) for e in evidence)
        ),
        None,
    )
    return {
        "hit_at_k": int(any(found)),
        "evidence_recall_at_k": sum(found) / len(found),
        "mrr_at_k": 1 / rank if rank else 0,
    }


def export_reviews(run_path: Path, output: Path) -> None:
    """Пустые оценки: их заполняет проверяющий, а не алгоритм поиска."""
    if output.exists():
        raise ValueError(
            "Файл разметки уже существует; выберите другой путь, чтобы не потерять оценки"
        )
    fields = ["key", "correct", "supported", "version_error", "reviewer_kind", "notes"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in read_jsonl(run_path):
            if "answer" in row:
                writer.writerow({"key": row["key"]})


def read_reviews(path: Path | None) -> dict:
    if path is None:
        return {}
    reviews = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["key"] in reviews:
                raise ValueError(f"Повтор оценки: {row['key']}")
            for field in ("correct", "supported", "version_error"):
                if row[field] not in {"0", "1", ""}:
                    raise ValueError(f"Оценка {field} должна быть 0, 1 или пустой")
            if all(row[f] != "" for f in ("correct", "supported", "version_error")):
                if row.get("reviewer_kind") not in {"human", "assistant"}:
                    raise ValueError("Укажите reviewer_kind: human или assistant")
                reviews[row["key"]] = row
    return reviews


def success(row: dict, review: dict) -> int:
    answer, question = row["answer"], row["question"]
    correct = review["correct"] == "1" and review["version_error"] == "0"
    if answer["format_errors"]:
        return 0
    if not question["answerable"]:
        return int(correct and answer["status"] == "insufficient_evidence")
    return int(correct and answer["status"] == "answered" and review["supported"] == "1")


def summarize(rows: list[dict], reviews: dict) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        groups[(row["method"], row["language"], "all", "all")].append(row)
        for dimension in ("version", "category", "answerable", "query_style"):
            groups[
                (row["method"], row["language"], dimension, str(row["question"][dimension]))
            ].append(row)
    summary = []
    for (method, language, dimension, value), group in groups.items():
        item = {
            "method": method,
            "language": language,
            "dimension": dimension,
            "value": value,
            "n": len(group),
            "errors": sum("error" in r for r in group),
        }
        item["unique_questions"] = len({r["question"]["id"] for r in group})
        for metric in ("hit_at_k", "evidence_recall_at_k", "mrr_at_k"):
            values = [
                r["retrieval"][metric]
                for r in group
                if r.get("retrieval", {}).get(metric) is not None
            ]
            item[metric] = mean(values) if values else None
        answered = [r for r in group if "answer" in r]
        reviewed = [r for r in answered if r["key"] in reviews]
        item["reviewed"] = len(reviewed)
        item["human_reviewed"] = sum(
            reviews[r["key"]].get("reviewer_kind") == "human" for r in reviewed
        )
        item["assistant_reviewed"] = sum(
            reviews[r["key"]].get("reviewer_kind") == "assistant" for r in reviewed
        )
        # Не публикуем итоговую точность по выборочно размеченным ответам.
        complete = len(reviewed) + item["errors"] == len(group) and bool(answered)
        item["success_rate"] = (
            sum(success(r, reviews[r["key"]]) for r in reviewed) / len(group) if complete else None
        )
        item["content_accuracy"] = (
            sum(int(reviews[r["key"]]["correct"]) for r in reviewed) / len(group)
            if complete
            else None
        )
        by_seed = defaultdict(list)
        for r in reviewed:
            by_seed[r.get("seed", 0)].append(success(r, reviews[r["key"]]))
        seed_scores = [mean(values) for values in by_seed.values()]
        item["success_seed_std"] = (
            float(np.std(seed_scores, ddof=1))
            if complete and len(seed_scores) > 1 and not item["errors"]
            else None
        )
        context_recalls = [
            r["context_retrieval"]["evidence_recall_at_k"]
            for r in group
            if r.get("context_retrieval", {}).get("evidence_recall_at_k") is not None
        ]
        item["context_evidence_recall"] = mean(context_recalls) if context_recalls else None
        for label, key in (("retrieval", "retrieval_seconds"), ("total", "total_seconds")):
            times = [r[key] for r in group if key in r]
            item[label + "_p50"] = float(np.quantile(times, 0.5)) if times else None
            item[label + "_p95"] = float(np.quantile(times, 0.95)) if times else None
        charges = [
            r[stage]["usage"] for r in group for stage in ("translation", "answer") if stage in r
        ]
        item["prompt_tokens"] = sum(c.get("prompt_tokens", 0) for c in charges)
        item["completion_tokens"] = sum(c.get("completion_tokens", 0) for c in charges)
        costs = [c.get("cost_rub") for c in charges]
        item["known_cost_rub"] = sum(c for c in costs if isinstance(c, (int, float)))
        item["cost_available"] = sum(isinstance(c, (int, float)) for c in costs)
        substantive = [r for r in reviewed if r["answer"]["status"] == "answered"]
        item["version_leak_rate"] = (
            mean(int(reviews[r["key"]]["version_error"]) for r in substantive)
            if complete and substantive
            else None
        )
        for answerable, name in ((True, "false_refusal_rate"), (False, "correct_refusal_rate")):
            subset = [r for r in reviewed if r["question"]["answerable"] == answerable]
            values = [
                int(r["answer"]["status"] == "insufficient_evidence")
                * (int(reviews[r["key"]]["correct"]) if not answerable else 1)
                for r in subset
            ]
            item[name] = mean(values) if complete and values else None
        summary.append(item)
    return summary


def write_report(run_path: Path, reviews_path: Path | None, output: Path) -> None:
    rows = read_jsonl(run_path)
    reviews = read_reviews(reviews_path)
    unknown = reviews.keys() - {r["key"] for r in rows}
    if unknown:
        raise ValueError("Разметка содержит ключи из другого запуска")
    summary = summarize(rows, reviews)

    def fmt(value):
        return "—" if value is None else f"{value:.3f}"

    lines = [
        "# Результаты эксперимента",
        "",
        f"Записей: {len(rows)}. Полностью размечено: {len(reviews)}.",
        "",
        (
            "Пустая итоговая метрика означает, что оценка ещё не завершена. Источник оценок "
            "(human/assistant), разрезы и отклонение между seed указаны в JSON. N — число попыток, "
            "а не обязательно уникальных вопросов."
        ),
        "",
        "| Метод | Язык | N | Ошибок | Hit@k | Evidence recall@k | Правильность | Успех | p95, с |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in summary:
        if item["dimension"] == "all":
            lines.append(
                f"| {item['method']} | {item['language']} | {item['n']} | {item['errors']} | "
                f"{fmt(item['hit_at_k'])} | {fmt(item['evidence_recall_at_k'])} | "
                f"{fmt(item['content_accuracy'])} | {fmt(item['success_rate'])} | "
                f"{fmt(item['total_p95'])} |"
            )
    lines += [
        "",
        (
            "LLM без контекста оценивается по содержанию отдельно: подтверждённых источников "
            "у неё нет. Hit@k и MRR не измеряют полноту многосоставного ответа."
        ),
        "",
        (
            "Время включает загрузку компонентов при первом обращении; для вывода о скорости "
            "используйте достаточно запросов и указывайте режим запуска. Полные разрезы и расход — "
            "в соседнем JSON. Это отчёт по выполненным записям, а не подтверждение завершения всего test."
        ),
    ]
    problematic = [
        r
        for r in rows
        if "error" in r
        or (r["key"] in reviews and "answer" in r and not success(r, reviews[r["key"]]))
    ]
    lines += ["", "## Примеры ошибок", ""]
    if not problematic:
        lines.append(
            "Размеченных ошибок пока нет; это не подтверждает отсутствие ошибок в неразмеченных ответах."
        )
    for row in problematic[:10]:
        lines += [
            f"### {row['key']}",
            "",
            row["question"]["question_" + row["language"]],
            "",
            "Эталон: " + row["question"]["expected_answer"],
            "",
        ]
        if "answer" in row:
            lines += [
                "Ответ: " + str(row["answer"].get("answer", "")),
                "",
                "Комментарий: " + reviews.get(row["key"], {}).get("notes", ""),
                "",
            ]
        else:
            lines += ["Ошибка выполнения: " + str(row["error"]), ""]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    output.with_suffix(".json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
