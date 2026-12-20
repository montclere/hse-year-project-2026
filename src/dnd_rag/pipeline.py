"""Общий путь одного вопроса для CLI и HTTP."""

from typing import Any

from .config import Settings
from .generation import Generator, InvalidModelResponse
from .retrieval import Retriever


class Pipeline:
    def __init__(self, settings: Settings, generator: Generator | None = None):
        self.retriever = Retriever(settings)
        self.generator = generator
        self.top_k = settings.raw["retrieval"]["top_k"]
        self.seed = settings.raw["evaluation"]["seed"]

    def ask(self, question: str, version: str, method: str = "translated_bm25") -> dict[str, Any]:
        query, translation = question, None
        if method == "translated_bm25":
            if self.generator is None:
                raise ValueError("translated_bm25 использует API: нужен явный флаг --generate")
            translation = self.generator.translate(question, self.seed)
            if not translation["format_valid"]:
                raise InvalidModelResponse("Модель не вернула корректный перевод запроса")
            query = translation["query"]

        hits, elapsed = self.retriever.timed_search(
            query, version, "bm25" if translation else method, self.top_k
        )
        result = {
            "question": question,
            "version": version,
            "method": method,
            "hits": hits,
            "retrieval_seconds": elapsed,
            "search_query": query,
            "translation": translation,
        }
        if self.generator:
            result["answer"] = self.generator.answer(question, version, hits, method, self.seed)
        return result
