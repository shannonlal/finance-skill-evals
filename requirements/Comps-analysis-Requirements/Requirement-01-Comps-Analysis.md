# 4. Build the SEC data script, with tests

Dec 27, 2026. Working instructions for Claude Code in `finance-skill-evals`. Put this file in `notes/`. It covers Step 2 of `1-SETUP.md`: one branch, one script, and its pytest tests. It replaces the five separate branches listed in the first version of `3-CODE-STANDARDS.md`.

## Paste this into Claude Code

```text
Read notes/4-SEC-SCRIPT.md in full, then AGENTS.md. This is the only job for now.

Before you start, check that .claude/hooks/check.sh exists and passes. If it
does not, stop and tell me. Then tell me in a few lines what you will build and
anything that looks wrong.

After my OK, create the branch feat/comps-open-data-sec-script and work through
stages 1 to 4, one commit per stage. Then do stage 5 and stop. Show me the
comparison table and the balance sheet tags you found. Do not push.
```

**Needed from Shannon:** set the contact details SEC asks for, in the terminal, before starting Claude Code. They stay on your machine.

```bash
export SEC_USER_AGENT="Your Name you@example.com"
```

## What it does

You give it company tickers and a date. It downloads each company's reported figures from SEC EDGAR, a free public source, and prints them as JSON with the filing behind every number.

```bash
python3 fetch_sec.py TXN ADI MCHP NXPI ON --asof 2026-09-30
```

It ignores anything filed after the date. It does **not** calculate EBITDA, enterprise value, margins or multiples, and it does not add up debt. The skill decides those, and the evaluation tests how well. It does not fetch share prices, which SEC does not publish.

## Files

All in `plugins/comps-open-data/skills/comps-open-data/scripts/`. Standard library only.

| File | Job | Main functions |
|---|---|---|
| `facts.py` | Pick the right reported figure | `tag_rows(company, tag, taxonomy, unit)`, `by_period(rows, asof)`, `by_date(rows, asof)` |
| `ltm.py` | Last-twelve-month (LTM) maths | `ltm_parts(rows, end, asof)`, `ltm(rows, end, asof)` |
| `tags.py` | Which SEC tags to try. Data only, no logic | `LTM_FIGURES`, `BALANCE_LINES` |
| `figures.py` | One company's figures, using the three above | `period_end`, `prior_end`, `ltm_figure`, `balance_line`, `share_count` |
| `sec_client.py` | Download, retry, save a copy, ticker to CIK | `contact`, `download`, `cached`, `find_cik`, `load_company`, `SecError` |
| `fetch_sec.py` | The command people run | `main(argv)` returns 0, or 1 if anything is missing |

A CIK is the number SEC uses to identify a company.

## Rules the code must follow

**Dates and filings**

1. Use a figure only if it was `filed` on or before the as-of date.
2. If a period appears in several filings, the latest filing wins.
3. Use only 10-K and 10-Q filings and their amendments.
4. LTM = full year + this year to date - last year to date. At a year end, it is the full year.
5. This year to date must start where the full year ended. This stops an old full year being mixed with new figures.
6. Match on `start` and `end` dates, never on SEC's `fy` and `fp` fields.
7. Stop if the latest revenue period is more than 200 days before the as-of date. The company has probably changed tags.

**Choosing tags**

8. Try one tag for all periods first. Combine tags across periods only if no single tag works, and set `mixed_tags` to true so the reader can see it.
9. When D&A is built from parts, every part must be found. Depreciation alone is an error, not a smaller total.

**Missing data**

10. A missing LTM figure, cash or share count is an error. Leave it out of the output, name it in `errors`, and return 1. Never print zero in its place.
11. Short-term investments, debt and minority interest are different: many companies do not have them. If none is found, return `"status": "not_found"` with the last date it was seen. Never return zero, because "none found" and "none" are not the same.
12. One company failing must not stop the others.

**Downloading**

13. Send `SEC_USER_AGENT` with every request. If it is not set, say exactly what to set.
14. Retry on 429 and 5xx errors and dropped connections, waiting longer each time. Do not retry a 403.
15. Reuse a saved copy only if it was downloaded **after** the as-of date. An older copy may be missing filings, with no sign that anything is wrong.
16. Never fall back to remembered or built-in figures.

## Stages

One commit each. Copy only that stage's tests from the end of this file, run them and see them fail, then write the code. `check.sh` must pass before each commit.

- [ ] **1. LTM maths.** `facts.py`, `ltm.py`, `test_ltm.py`
- [ ] **2. Figures and tags.** `tags.py`, `figures.py`, `test_figures.py`, `data/txn_d_and_a.json`
- [ ] **3. Download.** `sec_client.py`, `test_sec_client.py`
- [ ] **4. Command.** `fetch_sec.py`, `test_fetch_sec.py`
- [ ] **5. Real run, then stop.** Run it on the five companies as of 2026-09-30 and compare with the table below. Then find the balance sheet tags, as described after it
- [ ] **6. Other companies.** After Shannon's OK, try QCOM, AMAT and JPM. The first two should give figures or a clear error. JPM is a bank, so an error for gross profit is the right answer. Add tags only where a filing shows they are needed, each with a test
- [ ] **7. Finish.** Shannon runs `/open-pr`. If there is no GitHub repo yet, stop after `check.sh` passes and leave the branch as it is

If a test here looks wrong, say so and explain. Do not change it to make it pass.

### Expected result, in US$ millions

LTM as of 2026-09-30. The script prints full dollars.

| | Period end | Revenue | Gross profit | Operating income | Net income | D&A |
|---|---|---|---|---|---|---|
| TXN | 2026-06-30 | 19,453 | 11,346 | 7,254 | 6,052 | 2,204 |
| ADI | 2026-08-01 | 13,882 | 9,134 | 4,935 | 4,135 | 1,971 |
| MCHP | 2026-06-30 | 5,122 | 3,083 | 795 | 478 | 675 |
| NXPI | 2026-06-28 | 13,185 | 7,384 | 4,213 | 2,975 | 779 |
| ON | 2026-07-03 | 6,198 | 2,338 | 670 | 630 | 789 |

These come from the earlier prototype, except TXN's D&A, which was read from the filings. They are a cross-check, not proof. If one differs, find out which is right from the filing. Do not adjust the code to match.

Two more to check: TXN's share count is 913,247,686, dated 2026-07-15. NXPI's minority interest is 362, dated 2026-06-28.

### Finding the balance sheet tags

The tags in `BALANCE_LINES` are a starting guess. Only NXPI's have been partly checked: its `LongTermDebtNoncurrent` appears in the 10-K and in none of its 2026 10-Qs, so its June debt is under another tag.

For each of the five companies, list every US-dollar tag with a value on the period end date whose name contains Debt, Borrowings, Notes, CommercialPaper, Investments, Securities or MinorityInterest. Do this as a one-off, not as part of the script. Show Shannon the list, compared with the balance sheet in the filing, before changing `tags.py`.

**Watch for overlap.** Some tags contain others. `LongTermDebt` often includes the current part, so adding it to `LongTermDebtCurrent` counts that debt twice. The script lists each line with its tag and never adds them. Put a short comment in `tags.py` where one tag includes another.

## TXN's D&A: why the tag rules exist

Read from SEC's data on Dec 27, 2026. This settles the open question in `1-SETUP.md`.

TXN changed the tag for its software amortization in the 10-Q filed on Jul 24, 2026. No single tag covers the LTM to June 2026:

| Period | `CapitalizedComputerSoftwareAmortization1` | `AmortizationOfIntangibleAssets` |
|---|---|---|
| Full year 2025 | 81 | not reported |
| Six months 2026 | not reported | 42 |
| Six months 2025 | 41 | 41 |

So amortization is 81 + 42 - 41 = 82. With depreciation of 1,918 + 1,088 - 884 = 2,122, D&A is 2,204. The newer tag also holds a value of 0 for full year 2023, which is how a careless script ends up with a wrong number and no error.

## For Shannon to confirm

These need finance judgement. The script does what the middle column says until you decide otherwise.

| Question | What the script does | Alternative |
|---|---|---|
| A company restates an old figure | Uses the newest version filed by the as-of date | Use the figure as first reported |
| No debt line is found | Says "not found" and carries on | Treat it as an error |
| D&A has no single total | Adds depreciation and amortization | Leave it out and report an error |

## Done when

- [ ] `check.sh` passes, with every test below included
- [ ] The five companies match the table, or each difference is explained from a filing
- [ ] Balance sheet tags are confirmed against the filings
- [ ] Every number in the output has a tag, period, form, filing date and accession number
- [ ] With an empty cache, turning off the network or removing `SEC_USER_AGENT` gives a clear message and no figures
- [ ] `SKILL.md` has not been touched. That is Step 3

## The tests

Copy these as they are. `conftest.py` is in `3-CODE-STANDARDS.md` and must be there first.

On Dec 27, 2026 all 35 passed against a trial version of the script with this same design, and `check.sh` passed too. Ten mistakes were planted in the calculation code, such as ignoring the as-of date or leaving out amortization, and the tests caught all ten. The trial version has **not** been run against live SEC data, so stage 5 is the first real run.

Add more tests where the code needs them. `test_figures.py` does not yet cover `prior_end` directly.

### tests/comps-open-data/test_ltm.py

```python
"""Last-twelve-month maths, on made-up numbers small enough to check by hand."""

import pytest
from ltm import ltm

ASOF = "2026-09-30"


def row(start, end, val, filed, form="10-Q"):
    return {"start": start, "end": end, "val": val, "filed": filed, "form": form}


YEAR = row("2025-01-01", "2025-12-31", 100, "2026-02-01", "10-K")
THIS_HALF = row("2026-01-01", "2026-06-30", 60, "2026-07-20")
LAST_HALF = row("2025-01-01", "2025-06-30", 45, "2025-07-20")
ROWS = [YEAR, THIS_HALF, LAST_HALF]


def test_ltm_is_year_plus_this_half_minus_last_half():
    assert ltm(ROWS, "2026-06-30", ASOF) == 115  # 100 + 60 - 45


def test_ltm_at_year_end_is_the_full_year():
    assert ltm(ROWS, "2025-12-31", ASOF) == 100


@pytest.mark.parametrize("missing", ROWS, ids=["year", "this_half", "last_half"])
def test_a_missing_period_is_an_error_not_a_zero(missing):
    with pytest.raises(LookupError, match="2026-06-30"):
        ltm([r for r in ROWS if r is not missing], "2026-06-30", ASOF)


def test_a_filing_after_the_as_of_date_is_ignored():
    late = THIS_HALF | {"val": 999, "filed": "2026-10-01"}
    assert ltm([*ROWS, late], "2026-06-30", ASOF) == 115


def test_a_filing_on_the_as_of_date_is_used():
    same_day = THIS_HALF | {"val": 70, "filed": ASOF}
    assert ltm([*ROWS, same_day], "2026-06-30", ASOF) == 125  # 100 + 70 - 45


def test_the_latest_filing_wins_whatever_the_order():
    restated = THIS_HALF | {"val": 70, "filed": "2026-08-15"}
    assert ltm([restated, *ROWS], "2026-06-30", ASOF) == 125  # 100 + 70 - 45


def test_a_single_quarter_is_not_mistaken_for_the_half_year():
    quarters = [
        row("2026-04-01", "2026-06-30", 31, "2026-07-20"),
        row("2025-04-01", "2025-06-30", 23, "2025-07-20"),
    ]
    assert ltm([*quarters, *ROWS], "2026-06-30", ASOF) == 115


def test_an_old_full_year_is_not_used_with_this_years_figures():
    stale = row("2023-01-01", "2023-12-31", 0, "2024-02-01", "10-K")
    with pytest.raises(LookupError, match="2023-12-31"):
        ltm([stale, THIS_HALF, LAST_HALF], "2026-06-30", ASOF)


def test_year_ends_that_move_by_a_week_still_match():
    rows = [
        row("2024-11-03", "2025-11-01", 100, "2025-11-25", "10-K"),
        row("2025-11-02", "2026-08-01", 80, "2026-08-20"),
        row("2024-11-03", "2025-08-02", 70, "2025-08-20"),
    ]
    assert ltm(rows, "2026-08-01", ASOF) == 110  # 100 + 80 - 70
    longer = [rows[0], row("2025-11-02", "2026-08-08", 80, "2026-08-20"), rows[2]]
    assert ltm(longer, "2026-08-08", ASOF) == 110
```

### tests/comps-open-data/data/txn_d_and_a.json

Real rows from SEC, trimmed to what the tests need. The rows filed in October are there on purpose, to prove they are ignored.

```json
{
  "facts": {
    "us-gaap": {
      "Depreciation": {
        "units": {
          "USD": [
            {"start": "2025-01-01", "end": "2025-06-30", "val": 884000000, "form": "10-Q", "filed": "2026-07-24", "accn": "0000097476-26-000152"},
            {"start": "2025-01-01", "end": "2025-09-30", "val": 1381000000, "form": "10-Q", "filed": "2026-10-23", "accn": "0000097476-26-000169"},
            {"start": "2025-01-01", "end": "2025-12-31", "val": 1918000000, "form": "10-K", "filed": "2026-02-06", "accn": "0000097476-26-000059"},
            {"start": "2026-01-01", "end": "2026-06-30", "val": 1088000000, "form": "10-Q", "filed": "2026-07-24", "accn": "0000097476-26-000152"},
            {"start": "2026-01-01", "end": "2026-09-30", "val": 1643000000, "form": "10-Q", "filed": "2026-10-23", "accn": "0000097476-26-000169"}
          ]
        }
      },
      "AmortizationOfIntangibleAssets": {
        "units": {
          "USD": [
            {"start": "2023-01-01", "end": "2023-12-31", "val": 0, "form": "10-K", "filed": "2024-02-02", "accn": "0000097476-24-000007"},
            {"start": "2025-01-01", "end": "2025-06-30", "val": 41000000, "form": "10-Q", "filed": "2026-07-24", "accn": "0000097476-26-000152"},
            {"start": "2025-01-01", "end": "2025-09-30", "val": 61000000, "form": "10-Q", "filed": "2026-10-23", "accn": "0000097476-26-000169"},
            {"start": "2026-01-01", "end": "2026-06-30", "val": 42000000, "form": "10-Q", "filed": "2026-07-24", "accn": "0000097476-26-000152"},
            {"start": "2026-01-01", "end": "2026-09-30", "val": 63000000, "form": "10-Q", "filed": "2026-10-23", "accn": "0000097476-26-000169"}
          ]
        }
      },
      "CapitalizedComputerSoftwareAmortization1": {
        "units": {
          "USD": [
            {"start": "2025-01-01", "end": "2025-06-30", "val": 41000000, "form": "10-Q", "filed": "2025-07-29", "accn": "0000097476-25-000036"},
            {"start": "2025-01-01", "end": "2025-12-31", "val": 81000000, "form": "10-K", "filed": "2026-02-06", "accn": "0000097476-26-000059"},
            {"start": "2026-01-01", "end": "2026-03-31", "val": 21000000, "form": "10-Q", "filed": "2026-04-24", "accn": "0000097476-26-000101"}
          ]
        }
      }
    }
  }
}
```

### tests/comps-open-data/test_figures.py

```python
"""Choosing tags and lines, using real TXN figures and small made-up companies."""

import json
from pathlib import Path

import pytest
from figures import balance_line, ltm_figure, period_end, share_count

ASOF = "2026-09-30"
END = "2026-06-30"
TXN = json.loads((Path(__file__).parent / "data" / "txn_d_and_a.json").read_text())


def company(tag, *rows, taxonomy="us-gaap", unit="USD"):
    return {"facts": {taxonomy: {tag: {"units": {unit: list(rows)}}}}}


def on(end, val, filed="2026-07-20"):
    return {"end": end, "val": val, "filed": filed, "form": "10-Q"}


def test_txn_d_and_a_matches_the_filings():
    # 10-K and July 10-Q, US$ millions: (1918 + 81) + (1088 + 42) - (884 + 41)
    assert ltm_figure(TXN, "d_and_a", END, ASOF)["value"] == 2_204_000_000


def test_txn_d_and_a_moves_on_when_the_october_filing_is_allowed():
    # (1918 + 81) + (1643 + 63) - (1381 + 61)
    result = ltm_figure(TXN, "d_and_a", "2026-09-30", "2026-10-31")
    assert result["value"] == 2_263_000_000


def test_a_figure_built_from_two_tags_says_so():
    result = ltm_figure(TXN, "d_and_a", END, ASOF)
    assert result["mixed_tags"] is True
    assert {s["tag"] for s in result["sources"]} == {
        "Depreciation",
        "AmortizationOfIntangibleAssets",
        "CapitalizedComputerSoftwareAmortization1",
    }


def test_depreciation_alone_is_an_error_not_a_partial_total():
    only = {"facts": {"us-gaap": {"Depreciation": TXN["facts"]["us-gaap"]["Depreciation"]}}}
    with pytest.raises(LookupError, match="d_and_a"):
        ltm_figure(only, "d_and_a", END, ASOF)


def test_revenue_that_stopped_being_reported_is_an_error():
    old = {"start": "2023-01-01", "end": "2023-12-31", "val": 5, "filed": "2024-02-01"}
    data = company("Revenues", old | {"form": "10-K"})
    with pytest.raises(LookupError, match="too old"):
        period_end(data, ASOF)


def test_every_debt_line_is_listed_and_not_added_up():
    data = company("LongTermDebtNoncurrent", on(END, 90))
    data["facts"]["us-gaap"]["LongTermDebtCurrent"] = {"units": {"USD": [on(END, 10)]}}
    lines = balance_line(data, "debt", END, ASOF)["lines"]
    assert [line["val"] for line in lines] == [90, 10]


def test_debt_from_an_older_balance_sheet_is_not_used():
    data = company("LongTermDebtNoncurrent", on("2025-12-31", 90))
    result = balance_line(data, "debt", END, ASOF)
    assert result["status"] == "not_found"
    assert result["lines"] == []
    assert result["last_seen"][0]["end"] == "2025-12-31"


def test_missing_cash_is_an_error():
    with pytest.raises(LookupError, match="cash"):
        balance_line(company("MinorityInterest", on(END, 1)), "cash", END, ASOF)


def test_a_share_count_older_than_the_period_is_an_error():
    tag = "EntityCommonStockSharesOutstanding"
    data = company(tag, on("2025-01-15", 7), taxonomy="dei", unit="shares")
    with pytest.raises(LookupError, match="share classes"):
        share_count(data, END, ASOF)
```

### tests/comps-open-data/test_sec_client.py

```python
"""Downloading and caching, with SEC replaced by canned answers."""

import io
import json
import urllib.error
import urllib.request

import pytest
import sec_client
from sec_client import SecError, cached, contact, download, find_cik

URL = "https://data.sec.gov/example"
TICKERS = {"0": {"cik_str": 97476, "ticker": "TXN", "title": "TEXAS INSTRUMENTS INC"}}


@pytest.fixture
def sec(monkeypatch):
    """Queue answers for SEC to give. Returns the queue and the requests made."""
    answers, requests = [], []

    def urlopen(request, timeout):
        requests.append(request)
        answer = answers.pop(0)
        if isinstance(answer, int):
            raise urllib.error.HTTPError(request.full_url, answer, "", {}, None)
        return io.BytesIO(json.dumps(answer).encode())

    monkeypatch.setenv("SEC_USER_AGENT", "Test Person test@example.com")
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(sec_client.time, "sleep", lambda seconds: None)
    return answers, requests


@pytest.mark.parametrize("value", [None, "", "Name only", "name@example.com"])
def test_missing_contact_details_say_what_to_set(monkeypatch, value):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    if value is not None:
        monkeypatch.setenv("SEC_USER_AGENT", value)
    with pytest.raises(SecError, match="SEC_USER_AGENT"):
        contact()


def test_contact_details_are_sent(sec):
    sec[0].append({"ok": 1})
    download(URL)
    assert sec[1][0].get_header("User-agent") == "Test Person test@example.com"


def test_a_busy_server_is_tried_again(sec):
    sec[0].extend([503, 429, {"ok": 1}])
    assert json.loads(download(URL)) == {"ok": 1}


def test_a_refusal_is_not_tried_again(sec):
    sec[0].append(403)
    with pytest.raises(SecError, match="403"):
        download(URL)
    assert len(sec[1]) == 1


def test_it_gives_up_with_a_clear_error(sec):
    sec[0].extend([503] * 4)
    with pytest.raises(SecError, match="after 4 tries"):
        download(URL)


def test_a_copy_saved_after_the_as_of_date_is_reused(sec, tmp_path):
    (tmp_path / "x_2026-10-05.json").write_text('{"saved": 1}')
    assert cached(URL, "x", "2026-09-30", tmp_path) == {"saved": 1}
    assert sec[1] == []


def test_a_copy_saved_on_or_before_the_as_of_date_is_replaced(sec, tmp_path):
    (tmp_path / "x_2026-09-30.json").write_text('{"saved": 1}')
    sec[0].append({"fresh": 1})
    assert cached(URL, "x", "2026-09-30", tmp_path) == {"fresh": 1}


def test_an_unknown_ticker_is_named_in_the_error(sec, tmp_path):
    sec[0].append(TICKERS)
    with pytest.raises(SecError, match="NOPE"):
        find_cik("NOPE", "2026-09-30", tmp_path)
```

### tests/comps-open-data/test_fetch_sec.py

```python
"""The command people run, from saved data to printed JSON."""

import json

import fetch_sec
import pytest
from fetch_sec import main
from sec_client import SecError


def rows(year, half, last_half, before, half_before):
    def r(start, end, val, filed, form="10-Q"):
        return {"start": start, "end": end, "val": val, "filed": filed, "form": form}

    return [
        r("2025-01-01", "2025-12-31", year, "2026-02-01", "10-K"),
        r("2026-01-01", "2026-06-30", half, "2026-07-20"),
        r("2025-01-01", "2025-06-30", last_half, "2025-07-20"),
        r("2024-01-01", "2024-12-31", before, "2025-02-01", "10-K"),
        r("2024-01-01", "2024-06-30", half_before, "2024-07-20"),
    ]


def made_up_company():
    tags = ["Revenues", "GrossProfit", "OperatingIncomeLoss", "NetIncomeLoss"]
    tags.append("DepreciationDepletionAndAmortization")
    gaap = {t: {"units": {"USD": rows(100, 60, 45, 80, 35)}} for t in tags}
    cash = {"end": "2026-06-30", "val": 9, "filed": "2026-07-20", "form": "10-Q"}
    gaap["CashAndCashEquivalentsAtCarryingValue"] = {"units": {"USD": [cash]}}
    count = cash | {"end": "2026-07-15", "val": 5}
    dei = {"EntityCommonStockSharesOutstanding": {"units": {"shares": [count]}}}
    return {"cik": 1, "entityName": "MADE UP INC", "facts": {"us-gaap": gaap, "dei": dei}}


@pytest.fixture
def saved(monkeypatch):
    companies = {"GOOD": made_up_company()}

    def load(ticker, asof, cache):
        if ticker not in companies:
            raise SecError(f"{ticker}: not in SEC's ticker list")
        return companies[ticker]

    monkeypatch.setattr(fetch_sec, "load_company", load)
    return companies


def test_a_complete_company_prints_figures_and_succeeds(saved, capsys):
    assert main(["good", "--asof", "2026-09-30"]) == 0
    company = json.loads(capsys.readouterr().out)["companies"]["GOOD"]
    assert company["ltm"]["revenue"]["value"] == 115  # 100 + 60 - 45
    assert company["prior_ltm"]["revenue"]["value"] == 90  # 80 + 45 - 35
    assert company["shares"]["val"] == 5


def test_one_bad_ticker_does_not_hide_the_others(saved, capsys):
    assert main(["NOPE", "GOOD", "--asof", "2026-09-30"]) == 1
    printed = capsys.readouterr()
    assert "GOOD" in json.loads(printed.out)["companies"]
    assert "NOPE" in printed.err


def test_a_missing_figure_is_left_out_and_reported(saved, capsys):
    del saved["GOOD"]["facts"]["us-gaap"]["GrossProfit"]
    assert main(["GOOD", "--asof", "2026-09-30"]) == 1
    printed = capsys.readouterr()
    assert "gross_profit" not in json.loads(printed.out)["companies"]["GOOD"]["ltm"]
    assert "GOOD gross_profit" in printed.err


def test_a_future_as_of_date_is_rejected(saved):
    with pytest.raises(SystemExit):
        main(["GOOD", "--asof", "2999-01-01"])
```