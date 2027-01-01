from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.log import EvalLog
from inspect_ai.scorer import CORRECT, INCORRECT, Score, accuracy, scorer
from inspect_ai.solver import solver
from openpyxl import load_workbook

WORKBOOK = Path(__file__).parent / "data" / "test5.xlsx"
CELLS = {"TXN": "D22", "ADI": "D23", "MCHP": "D24"}
TOLERANCE = 10  # US$ millions. Catches ADI's 159 of short-term investments


@solver
def read_workbook():
    async def solve(state, generate):
        sheet = load_workbook(WORKBOOK, data_only=True)["Comps"]
        cell = CELLS[state.input_text]
        state.output.completion = str(sheet[cell].value)
        return state

    return solve


@scorer(metrics=[accuracy()])
def close_enough():
    async def score(state, target):
        answer = state.output.completion
        try:
            got = float(answer)
        except ValueError:
            reason = f"growth is not a number: {answer!r}"
            return Score(value=INCORRECT, answer=answer, explanation=reason)
        expected = float(target.text)
        right = abs(got - expected) <= TOLERANCE
        return Score(value=CORRECT if right else INCORRECT, answer=f"{got:,.1f}")

    return score


@task
def growth() -> Task:
    return Task(
        dataset=[
            Sample(id="TXN", input="TXN", target="262842.5"),
            Sample(id="ADI", input="ADI", target="199028.6"),
            Sample(id="MCHP", input="MCHP", target="48803.8"),
        ],
        solver=read_workbook(),
        scorer=close_enough(),
    )


def check(log: EvalLog) -> None:
    wrong = [s.id for s in log.samples if s.scores["close_enough"].value != "C"]
    assert not wrong, f"wrong growth for: {wrong}"
