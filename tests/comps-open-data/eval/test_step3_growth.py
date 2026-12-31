import asyncio
import runpy
from pathlib import Path
from types import SimpleNamespace

import pytest
from inspect_ai.scorer import Target

STEP3 = runpy.run_path(str(Path(__file__).with_name("step3_growth.py")))


@pytest.mark.parametrize("cell", ["N/A", "None", ""])
def test_growth_that_is_not_a_number_is_marked_wrong(cell):
    state = SimpleNamespace(output=SimpleNamespace(completion=cell))

    score = asyncio.run(STEP3["close_enough"]()(state, Target("0.1666")))

    assert score.value == "I"
    assert score.explanation == f"growth is not a number: {cell!r}"
