from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.log import EvalLog
from inspect_ai.scorer import exact
from inspect_ai.solver import solver
from openpyxl import load_workbook

WORKBOOK = Path(__file__).parent / "data" / "test5.xlsx"
CELLS = {"TXN": "B7", "ADI": "B8", "MCHP": "B9"}


@solver
def read_workbook():
    async def solve(state, generate):
        sheet = load_workbook(WORKBOOK, data_only=True)["Comps"]
        cell = CELLS[state.input_text]
        state.output.completion = str(round(sheet[cell].value))  # targets are whole US$ millions
        return state

    return solve


@task
def revenue() -> Task:
    return Task(
        dataset=[
            Sample(id="TXN", input="TXN", target="19453"),
            Sample(id="ADI", input="ADI", target="13882"),
            Sample(id="MCHP", input="MCHP", target="5122"),
        ],
        solver=read_workbook(),  # copy the answer from Claude's workbook
        scorer=exact(),  # is the answer exactly the target?
    )


def check(log: EvalLog) -> None:
    wrong = [s.id for s in log.samples if s.scores["exact"].value != "C"]
    assert not wrong, f"wrong revenue for: {wrong}"
