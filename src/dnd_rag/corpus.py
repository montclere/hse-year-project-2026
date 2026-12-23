"""Очистка SRD, разделы с происхождением и чанки без потери текста."""

import html
import re
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

from lxml import html as lxml_html

from .storage import file_hash, fingerprint, read_jsonl, write_json, write_jsonl


def normalize(text: str) -> str:
    return re.sub(r"[\W_]+", " ", unicodedata.normalize("NFKC", text).casefold()).strip()


def render_table(markup: str) -> str:
    """Развернуть rowspan/colspan, сохранив заголовки и значения таблицы."""
    table = lxml_html.fromstring(markup)
    pending: dict[int, tuple[str, int]] = {}
    rows = []
    for row in table.xpath(".//tr"):
        cells, column = [], 0
        for cell in row.xpath("./th|./td"):
            while column in pending:
                value, remaining = pending.pop(column)
                cells.append(value)
                if remaining > 1:
                    pending[column] = (value, remaining - 1)
                column += 1
            value = " ".join(" ".join(cell.itertext()).split()).replace("|", " / ")
            for _ in range(int(cell.get("colspan", "1"))):
                cells.append(value)
                span = int(cell.get("rowspan", "1"))
                if span > 1:
                    pending[column] = (value, span - 1)
                column += 1
        while column in pending:
            value, remaining = pending.pop(column)
            cells.append(value)
            if remaining > 1:
                pending[column] = (value, remaining - 1)
            column += 1
        if cells:
            rows.append(cells)
    if not rows:
        return ""
    width = max(map(len, rows))
    lines = ["| " + " | ".join(row + [""] * (width - len(row))) + " |" for row in rows]
    lines.insert(1, "| " + " | ".join(["---"] * width) + " |")
    caption = " ".join(table.xpath("./caption//text()"))
    return "\n\n" + (caption + "\n" if caption else "") + "\n".join(lines) + "\n\n"


def clean_text(text: str) -> str:
    text = re.sub(
        r"<table\b[^>]*>.*?</table>",
        lambda m: render_table(m[0]),
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\{#[^}]+\}", "", text)
    text = re.sub(r"</?[a-z][a-z0-9]*(?:\s[^<>]*)?/?>", "", text, flags=re.IGNORECASE)
    text = html.unescape(text).replace("\u00ad", "")
    text = "\n".join(line.rstrip() for line in text.splitlines())
    return re.sub(r"\n{3,}", "\n\n", text).strip()


@dataclass
class Section:
    section_id: str
    source_id: str
    version: str
    section_path: list[str]
    text: str
    pages: list[int]
    line_start: int | None
    source_path: str
    source_url: str
    license: str


def read_sections(source: dict, root: Path) -> list[Section]:
    path = root / source["path"]
    if source["format"] == "pages":
        parts = [(row["page"], row["text"]) for row in read_jsonl(path)]
    else:
        parts = [(None, path.read_text(encoding="utf-8"))]
    sections: list[Section] = []
    stack: list[tuple[int, str]] = []
    body: list[str] = []
    pages: set[int] = set()
    start_line, line_number, ordinal = None, 0, 0

    def flush():
        nonlocal body, pages, ordinal
        text = clean_text("\n".join(body))
        if text and stack and stack[0][1] not in source["exclude"]:
            ordinal += 1
            sections.append(
                Section(
                    f"{source['id']}:{ordinal:04d}",
                    source["id"],
                    source["version"],
                    [title for _, title in stack],
                    text,
                    sorted(pages),
                    start_line,
                    source["path"],
                    source["url"],
                    source["license"],
                )
            )
        body, pages = [], set()

    for page, text in parts:
        for line in text.splitlines():
            line_number += 1
            heading = re.match(r"^(#{1,6})\s+(.+)$", line)
            if heading:
                flush()
                level, title = len(heading[1]), clean_text(heading[2]).strip(" *_")
                while stack and stack[-1][0] >= level:
                    stack.pop()
                stack.append((level, title))
                start_line = line_number if page is None else None
            else:
                body.append(line)
            if page is not None:
                pages.add(page)
        body.append("")
    flush()
    return sections


def token_length(tokenizer, text: str) -> int:
    return len(tokenizer.encode(text, add_special_tokens=False, verbose=False))


def split_long(text: str, tokenizer, limit: int) -> list[str]:
    offsets = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True, verbose=False)[
        "offset_mapping"
    ]
    if not offsets:
        return []
    starts = [0] + [offsets[index][0] for index in range(limit, len(offsets), limit)]
    ends = starts[1:] + [len(text)]
    return [text[start:end].strip() for start, end in zip(starts, ends)]


def split_block(block: str, tokenizer, limit: int) -> list[str]:
    if token_length(tokenizer, block) <= limit:
        return [block]
    lines = block.splitlines()
    separator = next(
        (
            i
            for i, line in enumerate(lines)
            if re.fullmatch(r"[| :\-]+", line) and "|" in line and "-" in line
        ),
        None,
    )
    if separator is None:
        return split_long(block, tokenizer, limit)
    header = "\n".join(lines[: separator + 1])
    available = limit - token_length(tokenizer, header) - 4
    if available < 1:
        raise ValueError("Заголовок таблицы не помещается в чанк: увеличьте max_tokens")
    rows = [
        part for row in lines[separator + 1 :] for part in split_long(row, tokenizer, available)
    ]
    return [header + "\n" + row for row in rows]


def chunk_section(section: Section, tokenizer, max_tokens: int) -> list[dict]:
    heading = " > ".join(section.section_path)
    limit = max_tokens - token_length(tokenizer, "passage: " + heading + "\n") - 4
    if limit < 1:
        raise ValueError(f"Слишком длинный путь заголовков: {section.section_id}")
    blocks = [
        part
        for block in section.text.split("\n\n")
        if block.strip()
        for part in split_block(block, tokenizer, limit)
    ]
    texts, current = [], ""
    for block in blocks:
        candidate = (current + "\n\n" + block).strip()
        if current and token_length(tokenizer, candidate) > limit:
            texts.append(current)
            current = block
        else:
            current = candidate
    if current:
        texts.append(current)
    chunks = []
    for index, text in enumerate(texts, 1):
        full = heading + "\n" + text
        length = token_length(tokenizer, "passage: " + full)
        if length > max_tokens:
            raise ValueError(f"Чанк превышает лимит токенов: {section.section_id}, {length}")
        chunks.append(
            {
                **asdict(section),
                "chunk_id": f"{section.section_id}:{index:03d}",
                "text": text,
                "search_text": full,
                "tokens": length,
            }
        )
    return chunks


def prepare_corpus(settings) -> dict:
    from huggingface_hub import HfApi
    from transformers import AutoTokenizer

    cfg = settings.raw
    embedding = cfg["embedding"]
    revision = HfApi().model_info(embedding["model"], revision=embedding["revision"]).sha
    tokenizer = AutoTokenizer.from_pretrained(embedding["model"], revision=revision)
    sections = [
        section
        for source in cfg["corpus"]["sources"]
        for section in read_sections(source, settings.root)
    ]
    chunks, seen = [], set()
    for section in sections:
        key = (section.version, tuple(section.section_path), normalize(section.text))
        if key not in seen:
            chunks.extend(chunk_section(section, tokenizer, cfg["corpus"]["max_tokens"]))
            seen.add(key)
    if not chunks:
        raise ValueError("Корпус пуст: проверьте пути источников")
    manifest = {
        "sources": [
            {**source, "sha256": file_hash(settings.path(source["path"]))}
            for source in cfg["corpus"]["sources"]
        ],
        "embedding_model": embedding["model"],
        "embedding_revision": revision,
        "max_tokens": cfg["corpus"]["max_tokens"],
        "sections": len(sections),
        "chunks": len(chunks),
        "corpus_hash": fingerprint(chunks),
        "by_version": {v: sum(c["version"] == v for c in chunks) for v in ("2014", "2024")},
    }
    write_jsonl(settings.corpus_dir / "sections.jsonl", (asdict(s) for s in sections))
    write_jsonl(settings.corpus_dir / "chunks.jsonl", chunks)
    write_json(settings.corpus_dir / "manifest.json", manifest)
    return manifest
