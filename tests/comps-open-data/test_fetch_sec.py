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


def test_a_missing_prior_year_is_reported_and_this_year_is_kept(saved, capsys):
    revenue = saved["GOOD"]["facts"]["us-gaap"]["Revenues"]["units"]["USD"]
    revenue[:] = [r for r in revenue if r["end"] != "2024-12-31"]
    assert main(["GOOD", "--asof", "2026-09-30"]) == 1
    printed = capsys.readouterr()
    assert json.loads(printed.out)["companies"]["GOOD"]["ltm"]["revenue"]["value"] == 115
    assert "GOOD prior_ltm revenue" in printed.err


def test_a_line_that_disappeared_is_a_warning_and_not_an_error(saved, capsys):
    old = {"end": "2026-03-31", "val": 7, "filed": "2026-04-20", "form": "10-Q"}
    saved["GOOD"]["facts"]["us-gaap"]["LongTermDebtNoncurrent"] = {"units": {"USD": [old]}}
    assert main(["GOOD", "--asof", "2026-09-30"]) == 0
    printed = capsys.readouterr()
    [warning] = json.loads(printed.out)["warnings"]
    assert "GOOD long_term_debt" in warning
    assert f"WARNING {warning}" in printed.err


def test_the_output_states_its_unit_and_the_sign_of_each_source(saved, capsys):
    main(["GOOD", "--asof", "2026-09-30"])
    printed = json.loads(capsys.readouterr().out)
    assert printed["unit"] == "USD"
    sources = printed["companies"]["GOOD"]["ltm"]["revenue"]["sources"]
    # 100 + 60 - 45
    assert [(s["sign"], s["val"]) for s in sources] == [(1, 100), (1, 60), (-1, 45)]


def test_cost_of_revenue_is_optional_and_gross_profit_is_never_calculated(saved, capsys):
    gaap = saved["GOOD"]["facts"]["us-gaap"]
    assert main(["GOOD", "--asof", "2026-09-30"]) == 0
    assert "cost_of_revenue" not in capsys.readouterr().err
    gaap["CostOfRevenue"] = gaap.pop("GrossProfit")
    assert main(["GOOD", "--asof", "2026-09-30"]) == 1
    company = json.loads(capsys.readouterr().out)["companies"]["GOOD"]
    for period, value in (("ltm", 115), ("prior_ltm", 90)):
        assert company[period]["cost_of_revenue"]["value"] == value
        assert "gross_profit" not in company[period]


def test_figures_that_disagree_are_a_warning_and_not_an_error(saved, capsys):
    gaap = saved["GOOD"]["facts"]["us-gaap"]
    gaap["CostOfRevenue"] = gaap["GrossProfit"]  # 115 - 115 is not 115
    assert main(["GOOD", "--asof", "2026-09-30"]) == 0
    assert "WARNING GOOD ltm gross_profit" in capsys.readouterr().err


def test_cost_of_revenue_with_a_missing_period_is_an_error(saved, capsys):
    gaap = saved["GOOD"]["facts"]["us-gaap"]
    kept = [r for r in gaap["GrossProfit"]["units"]["USD"] if r["end"] != "2025-06-30"]
    gaap["CostOfRevenue"] = {"units": {"USD": kept}}
    assert main(["GOOD", "--asof", "2026-09-30"]) == 1
    assert "GOOD cost_of_revenue" in capsys.readouterr().err


def test_an_unknown_ticker_is_named_once(saved, monkeypatch, capsys):
    def load(ticker, asof, cache):
        raise SecError(f"{ticker} is not in SEC's ticker list. Check the spelling")

    monkeypatch.setattr(fetch_sec, "load_company", load)
    main(["NOPE", "--asof", "2026-09-30"])
    assert "ERROR NOPE is not in SEC's ticker list" in capsys.readouterr().err
