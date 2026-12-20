"""BM25 и точный поиск по компактной матрице эмбеддингов."""

import json
import re
import time

import numpy as np
from rank_bm25 import BM25Okapi

from .storage import fingerprint, read_jsonl, write_json


def words(text: str, remove_stopwords: bool = False) -> list[str]:
    tokens = re.findall(r"[^\W_]+", text.casefold())
    if not remove_stopwords:
        return tokens
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

    return [t for t in tokens if t not in ENGLISH_STOP_WORDS]


def load_corpus(directory):
    chunks = read_jsonl(directory / "chunks.jsonl")
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if fingerprint(chunks) != manifest["corpus_hash"]:
        raise ValueError("Файл чанков изменён после подготовки: пересоберите корпус и индекс")
    return chunks, manifest


def load_embedder(settings, manifest):
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(
        manifest["embedding_model"],
        revision=manifest["embedding_revision"],
        device=settings.raw["embedding"]["device"],
    )
    model.max_seq_length = settings.raw["embedding"]["max_length"]
    return model


def build_dense_index(settings) -> dict:
    chunks, manifest = load_corpus(settings.corpus_dir)
    model = load_embedder(settings, manifest)
    vectors = model.encode(
        ["passage: " + c["search_text"] for c in chunks],
        prompt="",
        batch_size=settings.raw["embedding"]["batch_size"],
        normalize_embeddings=True,
        show_progress_bar=True,
    )
    np.save(settings.corpus_dir / "embeddings.npy", vectors.astype(np.float32))
    index = {
        "corpus_hash": manifest["corpus_hash"],
        "rows": len(vectors),
        "dimensions": vectors.shape[1],
        "embedding_model": manifest["embedding_model"],
        "embedding_revision": manifest["embedding_revision"],
    }
    write_json(settings.corpus_dir / "index.json", index)
    return index


class Retriever:
    def __init__(self, settings):
        self.settings = settings
        self.chunks, self.manifest = load_corpus(settings.corpus_dir)
        self.positions = {
            v: np.array([i for i, c in enumerate(self.chunks) if c["version"] == v])
            for v in ("2014", "2024")
        }
        self.bm25 = {}
        self.model = None
        self.vectors = None

    def search(self, question: str, version: str, method: str, top_k: int) -> list[dict]:
        if method == "no_context":
            return []
        if version not in self.positions or top_k < 1:
            raise ValueError("Нужна версия 2014/2024 и положительный top_k")
        positions = self.positions[version]
        if len(positions) == 0:
            raise ValueError(f"В корпусе отсутствует версия {version}")
        if method == "bm25":
            remove_stopwords = self.settings.raw["retrieval"]["remove_stopwords"]
            if version not in self.bm25:
                self.bm25[version] = (
                    BM25Okapi([words(self.chunks[i]["text"], remove_stopwords) for i in positions]),
                    BM25Okapi(
                        [
                            words(self.chunks[i]["section_path"][-1], remove_stopwords)
                            for i in positions
                        ]
                    ),
                )
            body, titles = self.bm25[version]
            terms = words(question, remove_stopwords)
            scores = body.get_scores(terms) + self.settings.raw["retrieval"][
                "title_weight"
            ] * titles.get_scores(terms)
            matched = np.array(
                [
                    any(t in body_words or t in title_words for t in terms)
                    for body_words, title_words in zip(body.doc_freqs, titles.doc_freqs)
                ]
            )
            scores = np.where(matched, scores, -np.inf)
        elif method == "dense":
            if self.model is None:
                index = json.loads((self.settings.corpus_dir / "index.json").read_text())
                if any(
                    index[k] != self.manifest[k]
                    for k in ("corpus_hash", "embedding_model", "embedding_revision")
                ):
                    raise ValueError("Индекс относится к другому корпусу: выполните index")
                self.vectors = np.load(self.settings.corpus_dir / "embeddings.npy", mmap_mode="r")
                if self.vectors.shape != (len(self.chunks), index["dimensions"]):
                    raise ValueError("Число эмбеддингов не совпадает с числом чанков")
                self.model = load_embedder(self.settings, self.manifest)
            query = self.model.encode(["query: " + question], prompt="", normalize_embeddings=True)[
                0
            ]
            assert self.vectors is not None
            scores = self.vectors[positions] @ query
        else:
            raise ValueError(f"Неизвестный метод поиска: {method}")
        order = np.argsort(-scores, kind="stable")[:top_k]
        return [
            {"chunk": self.chunks[int(positions[i])], "score": float(scores[i])}
            for i in order
            if np.isfinite(scores[i])
        ]

    def timed_search(self, question, version, method, top_k):
        start = time.perf_counter()
        hits = self.search(question, version, method, top_k)
        return hits, time.perf_counter() - start
