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


def test_every_short_term_debt_line_is_listed_and_not_added_up():
    data = company("LongTermDebtCurrent", on(END, 90))
    data["facts"]["us-gaap"]["CommercialPaper"] = {"units": {"USD": [on(END, 10)]}}
    lines = balance_line(data, "short_term_debt", END, ASOF)["lines"]
    assert [line["val"] for line in lines] == [90, 10]


def test_debt_from_an_older_balance_sheet_is_not_used():
    data = company("LongTermDebtNoncurrent", on("2025-12-31", 90))
    result = balance_line(data, "long_term_debt", END, ASOF)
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
