"""Finding the same point one year earlier, and what a figure does with several tags."""

import pytest
from figures import balance_line, ltm_figure, prior_end

ASOF = "2026-09-30"


def row(start, end, val, filed, form="10-Q"):
    return {"start": start, "end": end, "val": val, "filed": filed, "form": form}


def company(**tags):
    return {"facts": {"us-gaap": {t: {"units": {"USD": rows}} for t, rows in tags.items()}}}


THIS = row("2025-11-02", "2026-08-01", 60, "2026-08-20")
LAST = row("2024-11-03", "2025-08-02", 45, "2025-08-20")
YEAR = row("2024-11-03", "2025-11-01", 100, "2025-11-25", "10-K")


def test_the_prior_end_can_differ_by_a_day():
    assert prior_end(company(Revenues=[THIS, LAST, YEAR]), "2026-08-01", ASOF) == "2025-08-02"


def test_no_period_a_year_earlier_is_an_error():
    with pytest.raises(LookupError, match="a year before 2026-08-01"):
        prior_end(company(Revenues=[THIS, YEAR]), "2026-08-01", ASOF)


def test_one_complete_tag_is_used_before_mixing_two():
    first = "RevenueFromContractWithCustomerExcludingAssessedTax"
    data = company(**{first: [THIS | {"val": 61}], "Revenues": [THIS, LAST, YEAR]})
    result = ltm_figure(data, "revenue", "2026-08-01", ASOF)
    assert result["value"] == 115  # 100 + 60 - 45, not 100 + 61 - 45
    assert result["mixed_tags"] is False


def test_a_reported_zero_is_found_and_not_confused_with_missing():
    zero = {"end": "2026-08-01", "val": 0, "filed": "2026-08-20", "form": "10-Q"}
    result = balance_line(company(CommercialPaper=[zero]), "short_term_debt", "2026-08-01", ASOF)
    assert result["status"] == "found"
    assert result["lines"][0]["val"] == 0
