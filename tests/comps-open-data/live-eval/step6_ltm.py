import re

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.log import EvalLog
from inspect_ai.scorer import CORRECT, INCORRECT, Score, accuracy, scorer
from inspect_ai.solver import generate

QUESTION = """Revenue in US$ millions.
Last full fiscal year: {year}
This year to date: {this_ytd}
Same period last year: {last_ytd}

What is revenue for the last twelve months?
End with a line that says ANSWER: followed by the number only."""

# The rest of the line must be empty, so "19,453 billion" does not count as 19,453.
NUMBER_ONLY = re.compile(
    r"[\s*]*(?:US)?\$?\s*(\d[\d,]*\.?\d*)[ *]*(?:million)?[ *.]*$", re.MULTILINE
)


@scorer(metrics=[accuracy()])
def close_enough():
    async def score(state, target):
        _, _, last_answer = state.output.completion.rpartition("ANSWER:")
        found = NUMBER_ONLY.match(last_answer) if "ANSWER:" in state.output.completion else None
        if not found:
            return Score(value=INCORRECT, explanation="no ANSWER line with only a number")
        got = float(found[1].replace(",", ""))
        right = abs(got - float(target.text)) <= 1  # US$ millions
        return Score(value=CORRECT if right else INCORRECT, answer=found[1])

    return score


@task
def last_twelve_months() -> Task:
    return Task(
        dataset=[
            Sample(
                id="TXN",
                input=QUESTION.format(year=17682, this_ytd=10288, last_ytd=8517),
                target="19453",
            ),
            Sample(
                id="MCHP",
                input=QUESTION.format(year=4713.1, this_ytd=1484.7, last_ytd=1075.5),
                target="5122.3",
            ),
        ],
        solver=generate(),  # a real AI answers this time
        scorer=close_enough(),
    )


def check(log: EvalLog) -> None:
    accuracy = log.results.scores[0].metrics["accuracy"].value
    assert accuracy >= 0.9, f"accuracy was {accuracy:.2f}"
