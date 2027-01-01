from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.log import EvalLog
from inspect_ai.scorer import exact
from inspect_ai.solver import solver
from openpyxl import load_workbook
from openpyxl.formula import Tokenizer
from openpyxl.formula.tokenizer import Token
from openpyxl.utils import range_boundaries

DATA = Path(__file__).parent / "data"


def points_at_itself(cell) -> bool:
    """True for a formula like =E12/B12 or =SUM(E10:E14) sitting in cell E12."""
    formula = str(cell.value or "")
    if not formula.startswith("="):
        return False
    parts = Tokenizer(formula).items
    return any(covers(part.value, cell) for part in parts if part.subtype == Token.RANGE)


def covers(reference: str, cell) -> bool:
    """True if a reference such as Comps!$E$10:$E$14 includes this cell."""
    sheet, _, cells = reference.rpartition("!")
    if sheet and sheet.strip("'") != cell.parent.title:
        return False
    try:
        left, top, right, bottom = range_boundaries(cells)
    except ValueError:  # a name such as Tax_Rate, not a cell
        return False
    # A whole column such as E:E has no top or bottom, and a whole row has no left or right.
    in_columns = left is None or left <= cell.column <= right
    in_rows = top is None or top <= cell.row <= bottom
    return in_columns and in_rows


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
