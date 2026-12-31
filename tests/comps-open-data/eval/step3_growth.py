from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.log import EvalLog
from inspect_ai.scorer import CORRECT, INCORRECT, Score, accuracy, scorer
from inspect_ai.solver import solver
from openpyxl import load_workbook

WORKBOOK = Path(__file__).parent / "data" / "test5.xlsx"
CELLS = {"TXN": "C7", "ADI": "C8", "MCHP": "C9"}
TOLERANCE = 0.001  # 0.1 percentage points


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
        return Score(value=CORRECT if right else INCORRECT, answer=f"{got:.1%}")

    return score


@task
def growth() -> Task:
    return Task(
        dataset=[
            Sample(id="TXN", input="TXN", target="0.1666"),  # 19453 / 16675 - 1
            Sample(id="ADI", input="ADI", target="0.3365"),  # 13881.7 / 10386.8 - 1
            Sample(id="MCHP", input="MCHP", target="0.2093"),  # 5122.3 / 4235.8 - 1
        ],
        solver=read_workbook(),
        scorer=close_enough(),
    )


def check(log: EvalLog) -> None:
    wrong = [s.id for s in log.samples if s.scores["close_enough"].value != "C"]
    assert not wrong, f"wrong growth for: {wrong}"
