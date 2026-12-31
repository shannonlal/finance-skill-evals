"""The skill's instructions: right wiring, and nothing fixed before the evaluation."""

import re
from pathlib import Path

import pytest
from tags import BALANCE_LINES, LTM_FIGURES

ROOT = Path(__file__).parents[3]
FOLDER = ROOT / "plugins" / "comps-open-data" / "skills" / "comps-open-data"
SKILL = (FOLDER / "SKILL.md").read_text()
ORIGINAL = (ROOT / "experiments" / "original" / "comps-analysis" / "SKILL.md").read_text()

# Known issues that v0.1 keeps on purpose. v0.2 fixes them and changes this list.
KEPT_UNTIL_V02 = [
    "- EBITDA calculation method (Gross Profit + D&A, or Operating Income + D&A)",
    "- How was Enterprise Value calculated? (Market Cap + Net Debt)",
    "- **Margin test**: Gross margin > EBITDA margin > Net margin (always true by definition)",
    "2. **Revenue** - Size metric (can be LTM, quarterly, or annual depending on context)",
    "3. **Revenue Growth** - Year-over-year percentage change",
    "=IFERROR(C7/D7, 0)       // Handle divide by zero",
    "│ MSFT     │ 261,400 │ 12.3%   │ 68.7%    │ 205,100 │ 78.4%  │",
    "│ GOOGL    │ 349,800 │ 11.8%   │ 57.9%    │ 239,300 │ 68.4%  │",
]


def data_section():
    return SKILL.split("## ⚠️ CRITICAL: Data Source (READ FIRST)")[1].split("## Overview")[0]


def test_the_name_matches_the_folder():
    assert re.search(r"^name: (.+)$", SKILL, re.M).group(1) == FOLDER.name


def test_the_description_fits_the_limit():
    text = SKILL.split("description: |\n")[1].split("\nlicense:")[0]
    assert len(text) <= 1024


def test_the_script_it_names_exists():
    assert "scripts/fetch_sec.py" in data_section()
    assert (FOLDER / "scripts" / "fetch_sec.py").is_file()


@pytest.mark.parametrize("word", ["Kensho", "FactSet", "Daloopa", "Bloomberg", "comps_example"])
def test_paid_sources_and_the_broken_link_are_gone(word):
    assert word not in SKILL


@pytest.mark.parametrize("line", KEPT_UNTIL_V02)
def test_known_issues_are_unchanged_until_v02(line):
    assert line in ORIGINAL
    assert line in SKILL


@pytest.mark.parametrize("hint", ["Operating Income + D&A", "Net Debt", "minus cash"])
def test_the_new_section_gives_no_definitions_away(hint):
    assert hint.lower() not in data_section().lower()


def test_nothing_else_from_the_original_was_changed():
    kept = set(SKILL.split("## Overview")[1].splitlines())
    lost = [r for r in ORIGINAL.split("## Overview")[1].splitlines() if r not in kept]
    named = ["Kensho", "FactSet", "Daloopa", "Bloomberg", "comps_example", "street consensus"]
    assert len(lost) == 9
    assert all(any(name in row for name in named) for row in lost)


@pytest.mark.parametrize("name", [*LTM_FIGURES, *BALANCE_LINES])
def test_every_figure_the_script_returns_is_named(name):
    assert f"`{name}`" in data_section()
