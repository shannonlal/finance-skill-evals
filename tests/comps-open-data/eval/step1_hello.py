from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.log import EvalLog
from inspect_ai.model import ModelOutput, get_model
from inspect_ai.scorer import includes
from inspect_ai.solver import generate


@task
def hello():
    reply = ModelOutput.from_content("mockllm/model", "hello there")
    return Task(
        dataset=[Sample(input="Say hello", target="hello")],
        solver=generate(),  # ask the AI
        scorer=includes(),  # is the target in the reply?
        model=get_model("mockllm/model", custom_outputs=[reply]),
    )


def check(log: EvalLog) -> None:
    accuracy = log.results.scores[0].metrics["accuracy"].value
    assert accuracy >= 1.0, f"accuracy was {accuracy}"
