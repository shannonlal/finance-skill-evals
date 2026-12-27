"""Warnings about figures that were found but do not agree with each other."""

import json
from pathlib import Path

import pytest
from checks import company_warnings
from figures import balance_line

ASOF = "2026-09-30"
REAL = json.loads((Path(__file__).parent / "data" / "balance_sheets.json").read_text())


def short_term_debt(borrowings, **lines):
    """A company result with these short-term debt lines and ShortTermBorrowings."""
    line = {
        "status": "found" if lines else "not_found",
        "lines": [{"tag": tag, "val": val} for tag, val in lines.items()],
        "overlaps": [{"tag": "ShortTermBorrowings", "val": borrowings}],
    }
    return {"balance_sheet": {"short_term_debt": line}}


def income(revenue, cost, gross_profit):
    figures = {"revenue": revenue, "cost_of_revenue": cost, "gross_profit": gross_profit}
    return {name: {"value": val} for name, val in figures.items() if val is not None}


def test_amat_short_term_debt_warning_shows_both_amounts():
    # 10-Q filed 2026-08-20: short-term debt 1,299 = 1,199 current part + 100 commercial paper.
    line = balance_line(REAL["AMAT"], "short_term_debt", "2026-07-26", ASOF)
    [warning] = company_warnings({"balance_sheet": {"short_term_debt": line}})
    assert "1,199,000,000" in warning
    assert "1,299,000,000" in warning
    assert "balance sheet in the filing" in warning


@pytest.mark.parametrize(
    "company",
    [
        short_term_debt(100, LongTermDebtCurrent=60, CommercialPaper=40),
        short_term_debt(40, LongTermDebtCurrent=60, CommercialPaper=40),
        short_term_debt(40, DebtCurrent=100),
        short_term_debt(0),
    ],
    ids=["equals_total", "equals_a_line", "debt_current_is_the_whole_line", "nothing_owed"],
)
def test_no_warning_when_short_term_borrowings_is_explained(company):
    assert company_warnings(company) == []


def test_borrowings_with_no_short_term_debt_line_give_a_warning():
    [warning] = company_warnings(short_term_debt(100))
    assert "ShortTermBorrowings is 100" in warning


@pytest.mark.parametrize("period", ["ltm", "prior_ltm"])
def test_gross_profit_that_does_not_match_gives_a_warning(period):
    [warning] = company_warnings({period: income(100, 60, 45)})  # 100 - 60 = 40, not 45
    assert warning.startswith(f"{period} gross_profit")
    assert "40" in warning
    assert "45" in warning


@pytest.mark.parametrize(
    "figures",
    [income(100, 60, 40), income(100, None, 45), income(100, 60, None), income(None, 60, 45)],
    ids=["matches", "no_cost", "no_gross_profit", "no_revenue"],
)
def test_no_gross_profit_warning_when_it_matches_or_cannot_be_checked(figures):
    assert company_warnings({"ltm": figures}) == []


def test_debt_reported_only_under_an_overlap_tag_gives_a_warning():
    tag = "LongTermDebtAndCapitalLeaseObligationsCurrent"
    line = {"status": "not_found", "lines": [], "overlaps": [{"tag": tag, "val": 480}]}
    [warning] = company_warnings({"balance_sheet": {"short_term_debt": line}})
    assert f"{tag} is 480" in warning


def test_a_figure_with_its_own_warning_is_included():
    figure = {"value": 85, "warning": "revenue: two tags disagree"}
    assert company_warnings({"ltm": {"revenue": figure}}) == ["ltm revenue: two tags disagree"]
