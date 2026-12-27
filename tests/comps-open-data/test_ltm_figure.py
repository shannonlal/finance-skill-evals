"""Tags that other companies need, and error messages people can read."""

import json
from pathlib import Path

import pytest
from figures import ltm_figure

ASOF = "2026-09-30"
DATA = Path(__file__).parent / "data"
AMAT = json.loads((DATA / "amat_d_and_a.json").read_text())
QCOM = json.loads((DATA / "qcom_cost.json").read_text())


def test_amat_d_and_a_matches_the_cash_flow_statements():
    # 10-K filed 2025-12-12 and 10-Q filed 2026-08-20, US$ millions: 435 + 413 - 321
    result = ltm_figure(AMAT, "d_and_a", "2026-07-26", ASOF)
    assert result["value"] == 527_000_000
    assert result["mixed_tags"] is False


def test_an_error_gives_each_reason_once():
    with pytest.raises(LookupError) as error:
        ltm_figure({"facts": {}}, "gross_profit", "2026-06-30", ASOF)
    assert str(error.value).count("no full year") == 1


def test_qcom_cost_of_revenue_matches_the_filings():
    # 10-K filed 2025-11-05 and 10-Q filed 2026-07-29, US$ millions: 19738 + 15138 - 14704
    result = ltm_figure(QCOM, "cost_of_revenue", "2026-06-28", ASOF)
    assert result["value"] == 20_172_000_000


def test_cost_of_goods_sold_is_used_when_that_is_the_tag_reported():
    rows = QCOM["facts"]["us-gaap"]["CostOfRevenue"]
    data = {"facts": {"us-gaap": {"CostOfGoodsAndServicesSold": rows}}}
    assert ltm_figure(data, "cost_of_revenue", "2026-06-28", ASOF)["value"] == 20_172_000_000
