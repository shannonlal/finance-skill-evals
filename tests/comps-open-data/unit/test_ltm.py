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
