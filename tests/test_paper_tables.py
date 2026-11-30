"""RESEARCH_PAPER.md must agree with the saved data and point at real files."""
import re
from pathlib import Path

import pytest

from experiments.paper_tables import all_tables, span, table

BRIEF = Path("RESEARCH_PAPER.md")
TABLES = all_tables()


def test_table_is_markdown():
    assert table(["a", "b"], [[1, "x"]]) == "| a | b |\n| --- | --- |\n| 1 | x |"


def test_span():
    assert span([3, 1, 2]) == "1 to 3"
    assert span([5, 5]) == "5"


@pytest.mark.parametrize("title,source,text", TABLES, ids=[t[0] for t in TABLES])
def test_brief_contains_the_generated_table(title, source, text):
    assert Path(source).is_file()
    assert f"**{title}** (source: `{source}`)\n\n{text}\n" in BRIEF.read_text(encoding="utf-8")


def test_every_file_named_in_the_brief_exists():
    text = BRIEF.read_text(encoding="utf-8")
    named = set(re.findall(r"`((?:docs|figures|experiments|sensorplace|tests)/[\w/]+\.\w+)`", text))
    named |= set(re.findall(r"\]\((figures/[^)]+)\)", text))
    assert named
    assert [f for f in sorted(named) if not Path(f).is_file()] == []


def test_every_figure_is_in_the_brief():
    text = BRIEF.read_text(encoding="utf-8")
    missing = [p.name for p in Path("figures").iterdir()
               if p.suffix in (".png", ".txt") and p.name not in text]
    assert missing == []
