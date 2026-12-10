"""Dev-опыты: один параметр за раз, без генерации и платных вызовов.

Запускать после сохранения dev-переводов: см. docs/RUNNING.md.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

import numpy as np

from dnd_rag.config import load_settings
from dnd_rag.evaluation import load_questions, retrieval_metrics
from dnd_rag.retrieval import Retriever
from dnd_rag.storage import file_hash, fingerprint, read_jsonl, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--translations", type=Path, required=True)
    args = parser.parse_args()
    settings = load_settings(Path("configs/baseline.toml"))
    questions_path = settings.path(settings.raw["evaluation"]["questions"])
    questions = [q for q in load_questions(questions_path) if q["split"] == "dev"]
    saved = read_jsonl(args.translations)
    if {r["question"]["id"] for r in saved} != {q["id"] for q in questions}:
        raise ValueError("Нужны переводы всех 40 dev-вопросов")
    for row in saved:
        q = next(q for q in questions if q["id"] == row["question"]["id"])
        if q["question_ru"] != row["question"]["question_ru"]:
            raise ValueError("Переводы относятся к другим формулировкам")
    translations = {r["question"]["id"]: r["search_query"] for r in saved}
    records = []

    def measure(retriever, label, method, k, queries, fraction=1, seed=None):
        for q in questions:
            hits = retriever.search(queries[q["id"]], q["version"], method, k)
            records.append(
                {
                    "variant": label,
                    "question_id": q["id"],
                    "answerable": q["answerable"],
                    "fraction": fraction,
                    "seed": seed,
                    **retrieval_metrics(q, hits),
                    "chunk_ids": [h["chunk"]["chunk_id"] for h in hits],
                }
            )

    r = Retriever(settings)
    for language in ("ru", "en"):
        queries = {q["id"]: q["question_" + language] for q in questions}
        for weight in (1, 3):
            settings.raw["retrieval"]["title_weight"] = weight
            measure(r, f"bm25_{language}_title{weight}", "bm25", 5, queries)
        measure(r, f"dense_{language}_k5_t384", "dense", 5, queries)
        measure(r, f"dense_{language}_k3_t384", "dense", 3, queries)
    settings.raw["retrieval"]["title_weight"] = 3
    measure(r, "translated_k5_t384", "bm25", 5, translations)
    measure(r, "translated_k3_t384", "bm25", 3, translations)
    settings.raw["retrieval"]["remove_stopwords"] = True
    r.bm25.clear()
    measure(r, "translated_stopwords", "bm25", 5, translations)
    settings.raw["retrieval"]["remove_stopwords"] = False
    r.bm25.clear()
    small_settings = load_settings(Path("configs/baseline.toml"))
    small_settings.raw["corpus"]["output"] += "-t256"
    small_settings.raw["corpus"]["max_tokens"] = 256
    small = Retriever(small_settings)
    measure(small, "translated_k5_t256", "bm25", 5, translations)
    for language in ("ru", "en"):
        queries = {q["id"]: q["question_" + language] for q in questions}
        measure(small, f"dense_{language}_k5_t256", "dense", 5, queries)

    # Это опыт с полнотой базы знаний, а не обучение на доле QA-эталонов.
    all_positions = r.positions
    samples = []
    for seed in (11, 22, 33):
        rng = np.random.default_rng(seed)
        sections = {}
        for version in ("2014", "2024"):
            ids = sorted({c["section_id"] for c in r.chunks if c["version"] == version})
            sections[version] = rng.permutation(ids).tolist()
        for fraction in (0.1, 0.25, 0.5, 1):
            selected = {
                v: set(ids[: max(1, round(len(ids) * fraction))]) for v, ids in sections.items()
            }
            r.positions = {
                v: np.array([i for i in positions if r.chunks[i]["section_id"] in selected[v]])
                for v, positions in all_positions.items()
            }
            r.bm25.clear()
            measure(r, "source_coverage", "bm25", 5, translations, fraction, seed)
            samples.append(
                {
                    "seed": seed,
                    "fraction": fraction,
                    "sections": {v: len(ids) for v, ids in selected.items()},
                    "sample_hash": fingerprint({v: sorted(ids) for v, ids in selected.items()}),
                }
            )
    grouped = defaultdict(list)
    for record in records:
        if record["answerable"]:
            grouped[(record["variant"], record["fraction"])].append(record)
    summary = []
    for (variant, fraction), group in grouped.items():
        seed_scores = defaultdict(list)
        for row in group:
            seed_scores[row["seed"]].append(row["evidence_recall_at_k"])
        means = [mean(values) for values in seed_scores.values()]
        summary.append(
            {
                "variant": variant,
                "fraction": fraction,
                "n": len(group),
                "hit_at_k": mean(row["hit_at_k"] for row in group),
                "evidence_recall": mean(row["evidence_recall_at_k"] for row in group),
                "seed_std": stdev(means) if len(means) > 1 else None,
            }
        )
    output = {
        "questions_sha256": file_hash(questions_path),
        "translations_sha256": file_hash(args.translations),
        "translation_source": str(args.translations),
        "corpus_hashes": [r.manifest["corpus_hash"], small.manifest["corpus_hash"]],
        "settings": settings.raw,
        "script_sha256": file_hash(Path(__file__)),
        "samples": samples,
        "summary": summary,
    }
    write_json(Path("reports/checkpoint_3/retrieval_experiments.json"), output)
    write_json(Path("runs/retrieval_experiments_details.json"), records)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
