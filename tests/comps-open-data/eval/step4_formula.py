import re
from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.log import EvalLog
from inspect_ai.scorer import exact
from inspect_ai.solver import solver
from openpyxl import load_workbook

DATA = Path(__file__).parent / "data"


def points_at_itself(cell) -> bool:
    """True for a formula like =E12/B12 sitting in cell E12."""
    formula = str(cell.value or "")
    itself = rf"(?<![A-Z$!]){cell.coordinate}(?!\d)"
    return formula.startswith("=") and re.search(itself, formula) is not None


@solver
def inspect_formulas():
    async def solve(state, generate):
        sheets = load_workbook(DATA / state.input_text)
        cells = [cell for sheet in sheets for row in sheet.iter_rows() for cell in row]
        broken = any(points_at_itself(cell) for cell in cells)
        state.output.completion = "broken" if broken else "works"
        return state

    return solve


@task
def formulas() -> Task:
    return Task(
        dataset=[
            Sample(id="test5", input="test5.xlsx", target="works"),
            Sample(id="test2", input="test2.xlsx", target="broken"),
        ],
        solver=inspect_formulas(),
        scorer=exact(),
    )


def check(log: EvalLog) -> None:
    wrong = [s.id for s in log.samples if s.scores["exact"].value != "C"]
    assert not wrong, f"formula check got these wrong: {wrong}"
