import re

from dnd_rag.corpus import Section, chunk_section, clean_text, read_sections
from dnd_rag.storage import write_jsonl


class WordTokenizer:
    """Тестовый токенизатор без скачивания модели."""

    def encode(self, text, **kwargs):
        return list(range(len(text.split())))

    def __call__(self, text, **kwargs):
        return {"offset_mapping": [m.span() for m in re.finditer(r"\S+", text)]}


def section(text):
    return Section(
        "srd:1",
        "srd",
        "2014",
        ["Equipment"],
        text,
        [],
        1,
        "rules.md",
        "https://example.com",
        "CC BY 4.0",
    )


def test_html_table_preserves_spans_values_and_caption():
    text = clean_text("""<table><caption>Weapons</caption>
        <tr><th>Weapon</th><th>Damage</th></tr>
        <tr><td rowspan="2">Sword</td><td>1d8</td></tr>
        <tr><td>1d10</td></tr></table>""")
    assert "Weapons" in text
    assert "| Sword | 1d8 |" in text
    assert "| Sword | 1d10 |" in text
    assert "<table" not in text


def test_cleaning_preserves_rule_conditions_and_link_labels():
    text = clean_text("**Rule** {#rule}\nIf [incapacitated](#incapacitated), speed is 0.<br>DC 15.")
    assert "incapacitated" in text and "speed is 0" in text and "DC 15" in text
    assert "#incapacitated" not in text


def test_long_paragraph_loses_no_words_and_obeys_limit():
    original = " ".join(f"word{i}" for i in range(90))
    chunks = chunk_section(section(original), WordTokenizer(), 24)
    assert len(chunks) > 1
    assert " ".join(c["text"] for c in chunks) == original
    assert all(c["tokens"] <= 24 for c in chunks)
    assert len({c["chunk_id"] for c in chunks}) == len(chunks)


def test_table_continuations_keep_header_and_all_rows():
    rows = [f"| item{i} | damage{i} |" for i in range(15)]
    table = "| Item | Damage |\n| --- | --- |\n" + "\n".join(rows)
    chunks = chunk_section(section(table), WordTokenizer(), 25)
    for row in rows:
        assert any(row in c["text"] and "| Item | Damage |" in c["text"] for c in chunks)


def test_sections_retain_pages_across_page_boundary(tmp_path):
    write_jsonl(
        tmp_path / "pages.jsonl",
        [
            {"page": 5, "text": "# Spells\n## Fireball\nA bright streak"},
            {"page": 6, "text": "continues here.\n## Shield\nA barrier."},
        ],
    )
    source = {
        "id": "srd",
        "version": "2024",
        "path": "pages.jsonl",
        "format": "pages",
        "url": "https://example.com",
        "license": "CC BY 4.0",
        "exclude": [],
    }
    sections = read_sections(source, tmp_path)
    assert sections[0].section_path == ["Spells", "Fireball"]
    assert sections[0].pages == [5, 6]
    assert "continues here" in sections[0].text
    assert sections[1].pages == [6]
