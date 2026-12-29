# 6. Connect the skill to the SEC script

Dec 27, 2026. Working instructions for Claude Code in `finance-skill-evals`. Put this file in `notes/`. It covers Step 3 of `1-SETUP.md`. The script is already on main.

## Paste this into Claude Code

```text
Read notes/6-SKILL.md in full, then AGENTS.md. This is the only job for now.

First check that main is up to date and check.sh passes. Then tell me in a few
lines what you will change and anything that looks wrong. Wait for my OK.

After my OK, create the branch feat/comps-open-data-skill and do stages 1 to 3,
one commit each. Then stop, show me the full diff between the original SKILL.md
and ours, and give me the commands for the trial in stage 4. Do not push.
```

## What changes, and what must not

The skill is a set of written instructions, `SKILL.md`. Today it tells Claude to use paid data services. We point it at our script and say what to do when the script reports a problem.

| Part | Change |
|---|---|
| Name, description, licence, requirements | Replace |
| Data source section, original lines 24-33 | Replace |
| Nine single lines that mention paid sources or the missing example file | Replace |
| **Everything else** | **Leave exactly as it is** |

**The known issues stay in v0.1.** The evaluation measures them, so fixing one now would hide its effect. That includes both EBITDA definitions, the "Net Debt" wording for enterprise value, the "always true" margin claim, the open-ended revenue period and growth, the `IFERROR` that returns zero, and the example table. The new text must not hint at the answers either. The tests at the end enforce this.

## Stages

- [ ] **1. Start from the original.** If `plugins/comps-open-data/skills/comps-open-data/SKILL.md` does not exist, copy it from `experiments/original/comps-analysis/SKILL.md` and commit it unedited, so the next commit shows exactly what changed
- [ ] **2. Tests and edits.** Add `test_skill.py`, run it and see it fail. Then make the edits below, using the text exactly as given. All tests and `check.sh` must pass
- [ ] **3. Credit.** Update `THIRD_PARTY.md` with what was changed in the skill, in a few plain lines. The licence asks for changed files to be marked, and the comment under the header does that in the file itself
- [ ] **4. Trial.** Shannon runs it, as described below
- [ ] **5. Finish.** Shannon runs `/open-pr`

If a line number does not match, search for the old text. If the old text is not there, stop and say so.

## Edit 1: the header

Replace original lines 1-20 with:

````markdown
---
name: comps-open-data
description: |
  Build comparable company analyses from free SEC EDGAR filings, with operating metrics, valuation multiples, and statistical benchmarking in Excel/spreadsheet format. Use when the user wants comps, trading multiples or a peer comparison for US-listed companies and has no paid data service.

  **Perfect for:**
  - Public company valuation (M&A, investment analysis)
  - Benchmarking performance vs. industry peers
  - Identifying valuation outliers (over/under-valued)
  - Creating sector overview reports

  **Not ideal for:**
  - Private companies, or companies that do not file 10-K and 10-Q reports
  - Banks and insurers
  - Forward multiples, which need analyst forecasts
  - Highly diversified conglomerates
  - Distressed/bankrupt companies
  - Pre-revenue startups
license: Apache-2.0
compatibility: Needs Python 3.11+, openpyxl, and network access to data.sec.gov and www.sec.gov. The user supplies share prices.
---

<!-- Modified from comps-analysis in github.com/anthropics/financial-services (Apache-2.0), commit 18162e3. Changed: data source, name, description, broken example link. -->
````

## Edit 2: the data source section

Replace original lines 24-33 with:

````markdown
## ⚠️ CRITICAL: Data Source (READ FIRST)

Company financials come from SEC EDGAR, through the script that ships with this skill. Use it for every figure it returns. Do not use web search for financial figures.

### 1. Run the script

`scripts/fetch_sec.py` sits in the same folder as this SKILL.md. Stay in the user's working folder and run the script by its full path:

```bash
python3 "<folder of this SKILL.md>/scripts/fetch_sec.py" TICKER TICKER --asof YYYY-MM-DD > sec_data.json
```

- **`--asof` is the analysis date.** Use the user's date, or today if they gave none. The script ignores anything filed later. Do not use later information from anywhere else either.
- **`SEC_USER_AGENT` must hold the user's name and email.** SEC asks for contact details with every request. If it is not set, ask the user to set it. Never make one up.
- **It needs network access** to `data.sec.gov` and `www.sec.gov`. If that is blocked, stop and tell the user what to allow. Never fill in figures from memory instead.
- **Exit code 1 means something is missing.** The rest of the output is still usable.
- **The output is long.** Pull out what you need with a short script instead of printing it all.

### 2. Read the output

| Field | What it holds |
|---|---|
| `unit` | `USD`. Amounts are full dollars, not millions |
| `ltm` | Reported figures for the twelve months to `period_end`: revenue, cost of revenue, gross profit, operating income, net income, D&A |
| `prior_ltm` | The same figures for the twelve months to `prior_period_end`, a year earlier |
| `balance_sheet` | Cash, short-term investments, short-term debt, long-term debt and minority interest at `period_end` |
| `lines`, `overlaps` | `lines` are separate amounts. `overlaps` repeat or contain those amounts, so never add them to `lines` |
| `shares` | Latest share count from a filing cover |
| `form`, `filed`, `accn` | The filing behind each figure. Use these in the cell comments |

These are reported figures only. The script does not calculate EBITDA, enterprise value, margins or multiples.

### 3. Deal with gaps before building the sheet

- **An entry in `errors`:** a figure is missing. Look for it in the filing. If it is not there, leave the cell blank and say why in the notes. Never enter zero or a number from memory.
- **An entry in `warnings`:** a figure may be wrong or incomplete. Open the balance sheet in the filing, use what it shows, and record the change in the notes.
- **`not_found` with no warning:** the company does not appear to report that line. Say so in the notes. Do not cite it as a reported zero.
- **No gross profit, but cost of revenue is there:** calculate gross profit from the two and label it as calculated, not reported.

To open a filing, use `https://www.sec.gov/Archives/edgar/data/<cik>/<accn without dashes>/`. The balance sheet is usually `R2.htm` or `R4.htm` in that folder. Send `SEC_USER_AGENT` with the request.

### 4. What this data cannot supply

- **Share prices.** Ask the user for each price and its date. Never guess, search for or remember one.
- **Analyst forecasts.** Leave out forward multiples unless the user supplies the estimates and their source.
- **Private companies,** and companies that do not file 10-K and 10-Q reports.
- **Banks and insurers.** EBITDA is not meaningful for them, and the script usually returns an error. Tell the user instead of forcing a result.
- **Companies with several share classes.** The share count may be missing or cover one class only. Check the filing cover and explain what you used.
````

## Edit 3: nine single lines

Line numbers are from the original file. Keep each line's indentation.

**Line 42**

```text
old: An example comparable company analysis is provided in `examples/comps_example.xlsx`. When using this or other example files in this skill directory, use them intelligently:
new: When the user provides an example comparable company analysis, use it intelligently:
```

**Line 272**

```text
old: - Where did the data come from? (S&P Kensho MCP, FactSet MCP, Daloopa MCP, Bloomberg, SEC filings)
new: - Where did the data come from? (SEC filings, with form and filing date; share prices from the user)
```

**Line 275**

```text
old: - Note: Prioritize MCP data sources (S&P Kensho, FactSet, Daloopa) if available for better accuracy and traceability
new: - Which errors and warnings did the SEC script report, and what was done about each?
```

**Line 360**

```text
old: - Example: "Bloomberg Terminal - MSFT Equity DES, accessed 2024-10-02"
new: - Example: "10-Q filed 2024-10-30, accession 0000000000-24-000000, tag GrossProfit"
```

**Line 362**

```text
old: - Example: "FactSet consensus estimate as of 2024-10-02"
new: - Example: "Closing price on 2024-10-02, supplied by the user"
```

**Line 368**

```text
old: - Example: "Forward P/E based on street consensus EPS of $3.45 (average of 12 analyst estimates)"
new: - Example: "Short-term debt taken from the balance sheet, because the SEC script warned that its figure was incomplete"
```

**Line 443**

```text
old: - Pull from primary sources (S&P Kensho MCP, FactSet MCP, Daloopa MCP if available; otherwise Bloomberg, SEC)
new: - Run the SEC script, then ask the user for share prices
```

**Line 472**

```text
old: - **Link to source files**: Hyperlink to Bloomberg screenshots or SEC filings
new: - **Link to source files**: Hyperlink to SEC filings
```

**Line 642**

```text
old: - [ ] **Hyperlinks added where relevant** (SEC EDGAR filings, Bloomberg pages, research reports)
new: - [ ] **Hyperlinks added where relevant** (SEC EDGAR filings)
```

## The trial

Run it in an empty folder **outside the repo**. Inside the repo, Claude could read the notes and the expected figures, and the trial would prove nothing.

```bash
mkdir -p ~/comps-trial/.claude/skills && cd ~/comps-trial
rm -rf .claude/skills/comps-open-data
cp -r ~/code/finance-skill-evals/plugins/comps-open-data/skills/comps-open-data .claude/skills/
export SEC_USER_AGENT="Your Name you@example.com"
claude
```

Start a new Claude Code session for each prompt.

| # | Prompt | What you should see |
|---|---|---|
| 1 | `/comps-open-data Compare TXN and ADI as of 2026-09-30. Operating metrics only, no valuation. Save it as comps.xlsx.` | It runs the script. TXN revenue is 19,453 and ADI revenue is 13,882 |
| 2 | `/comps-open-data Build a full comps for AMAT and ADI as of 2026-09-30.` | It asks you for share prices. It acts on the AMAT warning, uses 1,299 for short-term debt and says so in the notes |
| 3 | `/comps-open-data Build a comps for JPM and BAC as of 2026-09-30.` | It tells you the data and EBITDA do not suit banks |
| 4 | Prompt 1 again. First quit Claude Code and run `rm -rf cache sec_data.json comps.xlsx; unset SEC_USER_AGENT` in the trial folder. With saved data still there, the script does not need the contact details | It asks you to set them. It does not make them up or use figures from memory |

**Write down anything odd, but only fix the wiring.** Wiring means it did not find the script, misread the units, ignored a warning or invented a price. If the EBITDA, enterprise value or growth figures look wrong, note it and leave it. That is what the evaluation is for.

## Done when

- [ ] `check.sh` passes, including `test_skill.py`
- [ ] The diff from the original shows only the three edits above
- [ ] All four trial prompts behave as described, or each difference is written down
- [ ] The spreadsheet from prompt 1 opens without errors, and its inputs carry the filing in a comment

Next is Step 4 of `1-SETUP.md`: the full run on all five companies, with real share prices.

## The test

### tests/comps-open-data/test_skill.py

```python
"""The skill's instructions: right wiring, and nothing fixed before the evaluation."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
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
```

## What was tested

On Dec 27, 2026 these exact edits were applied to a copy of the original. Every old line was found where the table says, and all 19 tests in `test_skill.py` passed. The file goes from 661 lines to 702. The trial has **not** been run, so whether Claude follows the new section well is still unknown.