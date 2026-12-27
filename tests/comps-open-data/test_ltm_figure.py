"""Tags that other companies need, and error messages people can read."""

import json
from pathlib import Path

import pytest
from figures import ltm_figure

ASOF = "2026-09-30"
AMAT = json.loads((Path(__file__).parent / "data" / "amat_d_and_a.json").read_text())


def test_amat_d_and_a_matches_the_cash_flow_statements():
    # 10-K filed 2025-12-12 and 10-Q filed 2026-08-20, US$ millions: 435 + 413 - 321
    result = ltm_figure(AMAT, "d_and_a", "2026-07-26", ASOF)
    assert result["value"] == 527_000_000
    assert result["mixed_tags"] is False


def test_an_error_gives_each_reason_once():
    with pytest.raises(LookupError) as error:
        ltm_figure({"facts": {}}, "gross_profit", "2026-06-30", ASOF)
    assert str(error.value).count("no full year") == 1
