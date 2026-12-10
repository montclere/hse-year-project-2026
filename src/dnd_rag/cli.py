"""Команды подготовки, поиска и воспроизводимого сравнения вариантов."""

import argparse
import json
import platform
import sys
import time
from datetime import UTC, datetime
from importlib.metadata import version as package_version
from itertools import product
from pathlib import Path

from openai import APIError

from .config import load_settings
from .corpus import prepare_corpus
from .evaluation import (
    export_reviews,
    load_questions,
    retrieval_metrics,
    validate_questions,
    write_report,
)
from .retrieval import Retriever, build_dense_index
from .storage import file_hash, fingerprint, read_jsonl, write_json


def run_evaluation(settings, args):
    from .generation import Generator

    questions_path = settings.path(settings.raw["evaluation"]["questions"])
    questions = load_questions(questions_path)
    validate_questions(questions, read_jsonl(settings.corpus_dir / "sections.jsonl"))
    questions = [q for q in questions if q["split"] == args.split]
    if args.limit is not None:
        questions = questions[: args.limit]
    if "translated_bm25" in args.methods and not args.generate:
        raise ValueError("translated_bm25 использует API: нужен явный флаг --generate")
    generator = Generator(settings) if args.generate else None
    retriever = Retriever(settings)
    seeds = args.seeds or [settings.raw["evaluation"]["seed"]]
    if any(len(values) != len(set(values)) for values in (args.methods, args.languages, seeds)):
        raise ValueError("Методы, языки и seed не должны повторяться в одном запуске")
    if not args.generate and len(seeds) > 1:
        raise ValueError("Повторы seed нужны для генерации, а не для детерминированного поиска")
    manifest = {
        "settings": settings.raw,
        "corpus": retriever.manifest,
        "questions_sha256": file_hash(questions_path),
        "selected_ids": [q["id"] for q in questions],
        "methods": args.methods,
        "languages": args.languages,
        "seeds": seeds,
        "generate": args.generate,
        "model": generator.model if generator else None,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "packages": {
            name: package_version(name)
            for name in (
                "numpy",
                "rank-bm25",
                "sentence-transformers",
                "openai",
                "scikit-learn",
                "torch",
                "transformers",
                "tokenizers",
                "huggingface-hub",
                "lxml",
                "python-dotenv",
            )
        },
        "code_hash": fingerprint(
            {p.name: file_hash(p) for p in sorted((settings.root / "src/dnd_rag").glob("*.py"))}
        ),
    }
    run_hash = fingerprint(manifest)
    manifest_path = args.output.with_suffix(".manifest.json")
    existing = []
    if args.output.exists():
        if not args.resume:
            raise ValueError("Результат уже существует: используйте --resume или новый --output")
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        if previous["run_hash"] != run_hash:
            raise ValueError("Настройки, код или данные изменились; нужен новый файл запуска")
        existing = read_jsonl(args.output)
    else:
        if args.resume:
            raise ValueError("Нет файла для продолжения")
        write_json(
            manifest_path,
            {**manifest, "run_hash": run_hash, "started_at": datetime.now(UTC).isoformat()},
        )
    done = {r["key"] for r in existing}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("a", encoding="utf-8") as stream:
        for question, language, method, seed in product(
            questions, args.languages, args.methods, seeds
        ):
            query = question["question_" + language]
            key = f"{question['id']}:{method}:{language}:{seed}"
            if key in done:
                continue
            needed_calls = 2 if method == "translated_bm25" else 1
            if generator and generator.calls + needed_calls > args.max_calls:
                print(
                    f"Выполнено {generator.calls} API-вызовов; остатка лимита не хватает "
                    "для следующей записи. Результат сохранён; "
                    "для продолжения используйте --resume."
                )
                return
            row = {
                "key": key,
                "question": question,
                "language": language,
                "method": method,
                "seed": seed,
                "run_hash": run_hash,
            }
            start = time.perf_counter()
            try:
                search_query = query
                search_method = method
                if method == "translated_bm25":
                    row["translation"] = generator.translate(query, seed)
                    if not row["translation"]["format_valid"]:
                        raise ValueError("Модель не вернула корректный перевод запроса")
                    search_query = row["translation"]["query"]
                    search_method = "bm25"
                row["search_query"] = search_query
                hits, elapsed = retriever.timed_search(
                    search_query,
                    question["version"],
                    search_method,
                    settings.raw["retrieval"]["top_k"],
                )
                row.update(hits=hits, retrieval_seconds=elapsed)
                row["retrieval"] = (
                    retrieval_metrics(question, hits)
                    if method != "no_context"
                    else {
                        "hit_at_k": None,
                        "evidence_recall_at_k": None,
                        "mrr_at_k": None,
                    }
                )
                if generator:
                    row["answer"] = generator.answer(query, question["version"], hits, method, seed)
                    if method != "no_context":
                        row["context_retrieval"] = retrieval_metrics(
                            question, [{"chunk": c} for c in row["answer"]["context"]]
                        )
                row["total_seconds"] = time.perf_counter() - start
            except Exception as exc:
                row["error"] = {
                    "type": type(exc).__name__,
                    "http_status": getattr(exc, "status_code", None),
                }
                row["total_seconds"] = time.perf_counter() - start
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                stream.flush()
                raise
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            print(key, "сохранён", flush=True)


def parser():
    cli = argparse.ArgumentParser(description="RAG по SRD 2014/2024")
    cli.add_argument("--config", type=Path, default=Path("configs/baseline.toml"))
    cli.add_argument(
        "--chunk-tokens", type=int, help="Другой размер чанка; данные сохраняются отдельно"
    )
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("prepare", "index", "validate-questions"):
        commands.add_parser(name)
    ask = commands.add_parser("ask")
    ask.add_argument("question")
    ask.add_argument("--version", choices=["2014", "2024"], required=True)
    ask.add_argument(
        "--method", choices=["bm25", "dense", "no_context", "translated_bm25"], default="bm25"
    )
    ask.add_argument("--generate", action="store_true", help="Выполнить платный запрос к LLM")
    ask.add_argument("--output", type=Path, help="Сохранить вопрос, контекст и ответ")
    ask.add_argument("--top-k", type=int)
    ask.add_argument("--title-weight", type=int)
    ask.add_argument("--stopwords", action=argparse.BooleanOptionalAction, default=None)
    evaluate = commands.add_parser("evaluate")
    evaluate.add_argument("--split", choices=["dev", "test"], default="dev")
    evaluate.add_argument(
        "--methods",
        nargs="+",
        choices=["bm25", "dense", "no_context", "translated_bm25"],
        default=["bm25", "dense"],
    )
    evaluate.add_argument("--languages", nargs="+", choices=["ru", "en"], default=["ru"])
    evaluate.add_argument("--seeds", nargs="+", type=int)
    evaluate.add_argument("--limit", type=int)
    evaluate.add_argument("--top-k", type=int)
    evaluate.add_argument("--title-weight", type=int)
    evaluate.add_argument("--stopwords", action=argparse.BooleanOptionalAction, default=None)
    evaluate.add_argument("--generate", action="store_true", help="Выполнить платные запросы к LLM")
    evaluate.add_argument(
        "--max-calls", type=int, default=10, help="Максимум API-вызовов за один запуск команды"
    )
    evaluate.add_argument("--output", type=Path, required=True)
    evaluate.add_argument("--resume", action="store_true")
    review = commands.add_parser("review")
    review.add_argument("--run", type=Path, required=True)
    review.add_argument("--output", type=Path, required=True)
    report = commands.add_parser("report")
    report.add_argument("--run", type=Path, required=True)
    report.add_argument("--reviews", type=Path)
    report.add_argument("--output", type=Path, required=True)
    return cli


def main():
    args = parser().parse_args()
    try:
        settings = load_settings(args.config)
        if args.chunk_tokens is not None:
            if not 0 < args.chunk_tokens <= settings.raw["embedding"]["max_length"] - 2:
                raise ValueError("Размер чанка не помещается в окно эмбеддера")
            settings.raw["corpus"]["max_tokens"] = args.chunk_tokens
            settings.raw["corpus"]["output"] += f"-t{args.chunk_tokens}"
        if getattr(args, "top_k", None) is not None:
            if args.top_k < 1:
                raise ValueError("top_k должен быть положительным")
            settings.raw["retrieval"]["top_k"] = args.top_k
        if getattr(args, "title_weight", None) is not None:
            if args.title_weight < 1:
                raise ValueError("Вес заголовка должен быть положительным")
            settings.raw["retrieval"]["title_weight"] = args.title_weight
        if getattr(args, "stopwords", None) is not None:
            settings.raw["retrieval"]["remove_stopwords"] = args.stopwords
        if args.command == "prepare":
            result = prepare_corpus(settings)
        elif args.command == "index":
            result = build_dense_index(settings)
        elif args.command == "validate-questions":
            result = validate_questions(
                load_questions(settings.path(settings.raw["evaluation"]["questions"])),
                read_jsonl(settings.corpus_dir / "sections.jsonl"),
            )
        elif args.command == "ask":
            if args.method == "translated_bm25" and not args.generate:
                raise ValueError("translated_bm25 использует API: нужен явный флаг --generate")
            from .generation import Generator

            generator = Generator(settings) if args.generate else None
            query, translation = args.question, None
            if args.method == "translated_bm25":
                translation = generator.translate(query, settings.raw["evaluation"]["seed"])
                if not translation["format_valid"]:
                    raise ValueError("Модель не вернула корректный перевод запроса")
                query = translation["query"]
            retriever = Retriever(settings)
            hits, elapsed = retriever.timed_search(
                query,
                args.version,
                "bm25" if translation else args.method,
                settings.raw["retrieval"]["top_k"],
            )
            result = {
                "question": args.question,
                "version": args.version,
                "method": args.method,
                "hits": hits,
                "retrieval_seconds": elapsed,
                "search_query": query,
                "translation": translation,
            }
            if args.generate:
                result["answer"] = generator.answer(
                    args.question,
                    args.version,
                    hits,
                    args.method,
                    settings.raw["evaluation"]["seed"],
                )
            if args.output:
                write_json(args.output, result)
        elif args.command == "evaluate":
            if args.max_calls < 1 or (args.limit is not None and args.limit < 1):
                raise ValueError("Лимит вопросов и число вызовов должны быть положительными")
            run_evaluation(settings, args)
            return
        elif args.command == "review":
            export_reviews(args.run, args.output)
            result = {"reviews": str(args.output)}
        else:
            write_report(args.run, args.reviews, args.output)
            result = {"report": str(args.output)}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, FileNotFoundError) as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2) from None
    except APIError as exc:
        body = exc.body if isinstance(exc.body, dict) else {}
        print(
            f"Ошибка API: HTTP {getattr(exc, 'status_code', '—')}, "
            f"{body.get('type', type(exc).__name__)}. "
            "Запуск остановлен, выполненные записи сохранены; скрытых повторов нет.",
            file=sys.stderr,
        )
        raise SystemExit(3) from None


if __name__ == "__main__":
    main()
