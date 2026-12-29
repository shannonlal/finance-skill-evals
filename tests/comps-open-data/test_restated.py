"""Twelve-month totals that may mix restated and original numbers."""

import json
from pathlib import Path

import pytest
from figures import ltm_figure

ASOF = "2026-09-30"
END = "2026-06-30"
BAC = json.loads((Path(__file__).parent / "data" / "bac_revenue.json").read_text())


def row(start, end, val, filed, form="10-Q"):
    return {"start": start, "end": end, "val": val, "filed": filed, "form": form}


YEAR = row("2025-01-01", "2025-12-31", 100, "2026-02-01", "10-K")
THIS = row("2026-01-01", "2026-06-30", 60, "2026-07-20")
LAST = row("2025-01-01", "2025-06-30", 45, "2025-07-20")
YEAR_RESTATED = YEAR | {"val": 110, "filed": "2026-08-15"}
THIS_RESTATED = THIS | {"val": 66, "filed": "2026-08-15"}
LAST_RESTATED = LAST | {"val": 50, "filed": "2026-08-15"}


def revenue(*rows, **others):
    tags = {"Revenues": rows} | others
    data = {"facts": {"us-gaap": {t: {"units": {"USD": list(r)}} for t, r in tags.items()}}}
    return ltm_figure(data, "revenue", END, ASOF)


def test_bac_mixes_restated_and_original_revenue():
    # 10-K filed 2026-02-25, 10-Qs filed 2026-07-31 and 2025-07-31, US$ millions:
    # 105856 + 55690 - 51195
    result = ltm_figure(BAC, "revenue", "2025-06-30", ASOF)
    assert result["value"] == 110_351_000_000
    warning = result["warning"]
    assert "2024-01-01 to 2024-12-31 changed from 101,887,000,000 to 105,856,000,000" in warning
    assert "2025-01-01 to 2025-06-30 changed from 53,829,000,000 to 55,690,000,000" in warning
    assert "2024-01-01 to 2024-06-30 did not" in warning
    assert "Check the filing" in warning


@pytest.mark.parametrize(
    "rows, value",
    [
        ([YEAR, THIS, LAST], 115),
        ([YEAR, THIS, LAST, YEAR_RESTATED, THIS_RESTATED, LAST_RESTATED], 126),
        ([YEAR, THIS, LAST, YEAR_RESTATED | {"filed": "2026-10-01"}], 115),
        ([YEAR, THIS, LAST, YEAR | {"filed": "2026-08-15"}], 115),
        ([YEAR, THIS, LAST, YEAR_RESTATED | {"form": "8-K"}], 115),
    ],
    ids=["none_restated", "all_restated", "after_the_as_of_date", "same_value_again", "other_form"],
)
def test_no_warning_when_the_parts_are_on_one_basis(rows, value):
    result = revenue(*rows)
    assert result["value"] == value
    assert "warning" not in result


def test_a_full_year_on_its_own_cannot_be_mixed():
    data = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [YEAR, YEAR_RESTATED]}}}}}
    result = ltm_figure(data, "revenue", "2025-12-31", ASOF)
    assert result["value"] == 110
    assert "warning" not in result


def test_a_second_warning_does_not_replace_the_first():
    other = [r | {"val": r["val"] * 2} for r in (YEAR, THIS, LAST)]
    tag = "RevenueFromContractWithCustomerExcludingAssessedTax"
    warning = revenue(*other, **{tag: [YEAR, THIS, LAST, YEAR_RESTATED]})["warning"]
    assert "Revenues is 230" in warning
    assert "changed from 100 to 110" in warning
