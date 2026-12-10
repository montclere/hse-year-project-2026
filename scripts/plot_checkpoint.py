"""Графики чекпоинта 3 из сохранённых метрик, без API."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

REPORTS = Path("reports/checkpoint_3")
FIGURES = Path("reports/figures")


def main():
    plt.switch_backend("Agg")
    FIGURES.mkdir(exist_ok=True)
    labels = {
        "no_context": "LLM без\nконтекста",
        "bm25": "BM25",
        "dense": "E5",
        "translated_bm25": "Перевод\n+ BM25",
    }
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, split, count in zip(axes, ("dev", "test"), (40, 80)):
        rows = json.loads((REPORTS / f"{split}_results.json").read_text())
        rows = [r for r in rows if r["dimension"] == "all" and r["language"] == "ru"]
        x = np.arange(len(rows))
        for offset, metric, color, label in (
            (-0.19, "content_accuracy", "#527b9c", "Правильность содержания"),
            (0.19, "success_rate", "#298575", "Подтверждённый успех"),
        ):
            bars = ax.bar(
                x + offset,
                [100 * r[metric] for r in rows],
                width=0.36,
                color=color,
                label=label,
            )
            ax.bar_label(bars, fmt="%.1f", fontsize=9, padding=3)
        ax.set_xticks(x, [labels[r["method"]] for r in rows])
        ax.set_title(f"{split}: {count} вопросов на метод")
        ax.set_ylim(0, 105)
        ax.grid(axis="y", alpha=0.2)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Доля вопросов, %")
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc="lower center", ncols=2, frameon=False)
    fig.suptitle("Качество ответов: оценка ассистентом по эталонам")
    fig.tight_layout(rect=(0, 0.1, 1, 0.94))
    fig.savefig(FIGURES / "checkpoint3_quality.png", dpi=180)
    plt.close(fig)

    data = json.loads((REPORTS / "retrieval_experiments.json").read_text())
    rows = [r for r in data["summary"] if r["variant"] == "source_coverage"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.errorbar(
        [100 * r["fraction"] for r in rows],
        [100 * r["evidence_recall"] for r in rows],
        yerr=[100 * r["seed_std"] for r in rows],
        marker="o",
        capsize=5,
        color="#298575",
    )
    ax.set(
        xlabel="Доля исходных разделов базы, %",
        ylabel="Evidence recall@5, %",
        title="Полнота базы знаний: перевод + BM25, dev",
        xticks=[10, 25, 50, 100],
        ylim=(0, 100),
    )
    ax.grid(alpha=0.2)
    fig.text(0.5, 0.01, "Среднее ± SD по 3 поднаборам. Это не обучение весов.", ha="center")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(FIGURES / "checkpoint3_source_coverage.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
