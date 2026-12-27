"""Which filings count, and which one wins."""

import pytest
from facts import by_date, by_period, tag_rows

ASOF = "2026-09-30"
CASH = {"end": "2026-06-30", "val": 9, "filed": "2026-07-20", "form": "10-Q", "tag": "A"}


@pytest.mark.parametrize("form, used", [("10-K/A", True), ("10-Q/A", True), ("8-K", False)])
def test_only_annual_and_quarterly_filings_count(form, used):
    assert bool(by_date([CASH | {"form": form}], ASOF)) is used


def test_the_first_tag_wins_when_one_filing_reports_both():
    other = CASH | {"val": 8, "tag": "B"}
    assert by_date([CASH, other], ASOF)["2026-06-30"]["tag"] == "A"


def test_balances_and_periods_are_kept_apart():
    quarter = CASH | {"start": "2026-04-01", "val": 5}
    assert by_date([CASH, quarter], ASOF)["2026-06-30"]["val"] == 9
    assert list(by_period([CASH, quarter], ASOF)) == [("2026-04-01", "2026-06-30")]


def test_a_tag_the_company_never_used_has_no_rows():
    assert tag_rows({"facts": {}}, "GrossProfit") == []
