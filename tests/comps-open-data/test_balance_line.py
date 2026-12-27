"""Which balance sheet tags are used, using real NXPI and ADI rows and made-up ones."""

import json
from pathlib import Path

import pytest
from figures import balance_line

ASOF = "2026-09-30"
END = "2026-06-30"
REAL = json.loads((Path(__file__).parent / "data" / "balance_sheets.json").read_text())
PERIOD_END = {"NXPI": "2026-06-28", "ADI": "2026-08-01"}
WHOLE = "LongTermDebtAndCapitalLeaseObligations"


def company(end=END, **values):
    def rows(val):
        return [{"end": end, "val": val, "filed": "2026-07-20", "form": "10-Q"}]

    return {"facts": {"us-gaap": {t: {"units": {"USD": rows(v)}} for t, v in values.items()}}}


def values(rows):
    return {row["tag"]: row["val"] for row in rows}


# Balance sheets in NXPI's 10-Q filed 2026-07-28 and ADI's filed 2026-08-19.
@pytest.mark.parametrize(
    "ticker, line, expected",
    [
        ("NXPI", "short_term_debt", {"DebtCurrent": 999_000_000}),
        ("NXPI", "long_term_debt", {WHOLE: 9_977_000_000}),
        (
            "ADI",
            "short_term_debt",
            {"LongTermDebtCurrent": 1_344_855_000, "CommercialPaper": 1_005_104_000},
        ),
        ("ADI", "long_term_debt", {"LongTermDebtNoncurrent": 6_771_624_000}),
        (
            "ADI",
            "short_term_investments",
            {"AvailableForSaleSecuritiesDebtSecuritiesCurrent": 159_064_000},
        ),
    ],
)
def test_lines_match_the_balance_sheet_in_the_filing(ticker, line, expected):
    result = balance_line(REAL[ticker], line, PERIOD_END[ticker], ASOF)
    assert result["status"] == "found"
    assert values(result["lines"]) == expected


def test_nxpi_borrowing_limit_is_not_listed_as_debt():
    # Its 10-Q says a $2 billion program with no commercial paper outstanding.
    result = balance_line(REAL["NXPI"], "short_term_debt", PERIOD_END["NXPI"], ASOF)
    assert "CommercialPaper" not in values(result["lines"])
    assert values(result["overlaps"])["CommercialPaper"] == 2_000_000_000


def test_total_long_term_debt_is_an_overlap_when_the_noncurrent_part_is_known():
    data = company(LongTermDebtNoncurrent=90, LongTermDebt=100)
    result = balance_line(data, "long_term_debt", END, ASOF)
    assert values(result["lines"]) == {"LongTermDebtNoncurrent": 90}
    assert values(result["overlaps"]) == {"LongTermDebt": 100}
    assert "note" not in result


def test_total_long_term_debt_is_used_with_a_note_when_it_is_the_only_one():
    result = balance_line(company(LongTermDebt=100), "long_term_debt", END, ASOF)
    assert values(result["lines"]) == {"LongTermDebt": 100}
    assert "current part" in result["note"]


def test_the_first_investment_tag_wins():
    data = company(MarketableSecuritiesCurrent=7, ShortTermInvestments=5)
    result = balance_line(data, "short_term_investments", END, ASOF)
    assert values(result["lines"]) == {"ShortTermInvestments": 5}
    assert values(result["overlaps"]) == {"MarketableSecuritiesCurrent": 7}


@pytest.mark.parametrize(
    "last_date, val, warned",
    [
        ("2026-03-31", 5, True),
        ("2025-05-26", 5, True),  # 400 days before 2026-06-30
        ("2025-05-25", 5, False),  # 401 days
        ("2026-03-31", 0, False),
    ],
)
def test_a_line_that_recently_disappeared_gives_a_warning(last_date, val, warned):
    data = company(end=last_date, ShortTermInvestments=val)
    result = balance_line(data, "short_term_investments", END, ASOF)
    assert result["status"] == "not_found"
    assert ("warning" in result) is warned
    if warned:
        assert "ShortTermInvestments" in result["warning"]
        assert last_date in result["warning"]


def test_one_part_of_a_line_disappearing_gives_a_warning():
    data = company(LongTermDebtCurrent=90)
    data["facts"]["us-gaap"] |= company(end="2026-03-31", CommercialPaper=10)["facts"]["us-gaap"]
    result = balance_line(data, "short_term_debt", END, ASOF)
    assert values(result["lines"]) == {"LongTermDebtCurrent": 90}
    assert "CommercialPaper was 10" in result["warning"]


def test_a_tag_that_is_still_reported_is_not_called_missing():
    data = company(end="2026-03-31", ShortTermBorrowings=500)
    now = company(ShortTermBorrowings=480)["facts"]["us-gaap"]["ShortTermBorrowings"]
    data["facts"]["us-gaap"]["ShortTermBorrowings"]["units"]["USD"] += now["units"]["USD"]
    assert "warning" not in balance_line(data, "short_term_debt", END, ASOF)
