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


def year(val, tag):
    row = {"start": "2025-07-01", "end": "2026-06-30", "val": val, "filed": "2026-08-01"}
    return {tag: {"units": {"USD": [row | {"form": "10-K"}]}}}


@pytest.mark.parametrize("other, warned", [(100, True), (85, False)])
def test_two_revenue_tags_that_disagree_give_a_warning(other, warned):
    used = year(85, "RevenueFromContractWithCustomerExcludingAssessedTax")
    data = {"facts": {"us-gaap": used | year(other, "Revenues")}}
    result = ltm_figure(data, "revenue", "2026-06-30", ASOF)
    assert result["value"] == 85
    assert ("warning" in result) is warned
    if warned:
        assert "Revenues is 100" in result["warning"]


def test_separate_software_amortization_gives_a_warning():
    data = year(300, "Depreciation") | year(200, "AmortizationOfIntangibleAssets")
    data |= year(80, "CapitalizedComputerSoftwareAmortization1")
    result = ltm_figure({"facts": {"us-gaap": data}}, "d_and_a", "2026-06-30", ASOF)
    assert result["value"] == 500
    assert "CapitalizedComputerSoftwareAmortization1 is 80" in result["warning"]
