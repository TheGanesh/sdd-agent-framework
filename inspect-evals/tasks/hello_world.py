"""Stage 0: confirm Inspect AI install.

Single Sample, single deterministic Scorer, one LLM call. If this runs and
`inspect view` shows a green result, your install is working.

    inspect eval inspect-evals/tasks/hello_world.py --model anthropic/claude-opus-4-7
    inspect view
"""

from __future__ import annotations

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.scorer import includes
from inspect_ai.solver import generate


@task
def hello_world() -> Task:
    return Task(
        dataset=[
            Sample(
                input="Reply with the literal string 'SDD AGENT READY'.",
                target="SDD AGENT READY",
            )
        ],
        solver=generate(),
        scorer=includes(),
    )
