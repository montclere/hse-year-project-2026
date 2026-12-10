"""Загрузка единого TOML-файла; пути считаются от корня проекта."""

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Settings:
    root: Path
    raw: dict

    def path(self, value: str) -> Path:
        return self.root / value

    @property
    def corpus_dir(self) -> Path:
        return self.path(self.raw["corpus"]["output"])


def load_settings(path: Path) -> Settings:
    path = path.resolve()
    root = path.parent
    while not (root / "pyproject.toml").is_file():
        if root == root.parent:
            raise ValueError("Файл конфигурации должен находиться внутри проекта с pyproject.toml")
        root = root.parent
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    if not 0 < raw["corpus"]["max_tokens"] <= raw["embedding"]["max_length"] - 2:
        raise ValueError("Размер чанка должен быть положительным и помещаться в окно эмбеддера")
    if min(raw["retrieval"]["top_k"], raw["retrieval"]["title_weight"]) < 1:
        raise ValueError("top_k и title_weight должны быть положительными")
    return Settings(root, raw)
