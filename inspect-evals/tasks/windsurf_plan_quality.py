"""Stage A: plan-quality only — grades human-captured Windsurf /plan outputs.

This Task uses a no-op Solver: it returns the captured Windsurf output verbatim
(stored in Sample.metadata["captured_output"]) and grades it. This is the
pattern when the thing you're evaluating runs in an IDE you can't invoke
programmatically — capture once, grade many times.

Add captures under dataset/captures/<STORY-ID>/captured_spec.md, then:

    inspect eval inspect-evals/tasks/windsurf_plan_quality.py --model anthropic/claude-opus-4-7
    inspect view
"""

from __future__ import annotations

from inspect_ai import Task, task
from inspect_ai.solver import Generate, Solver, TaskState, solver

from dataset import load_capture_dataset
from scorers import plan_quality


@solver
def return_captured_output() -> Solver:
    """No-op Solver: emits Sample.metadata['captured_output'] as the response.

    Use this when the candidate output was produced *outside* Inspect AI
    (e.g. by a human triggering a Windsurf slash command) and you only want
    to grade it.
    """

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        captured = state.metadata.get("captured_output") or ""
        state.output.completion = captured
        return state

    return solve


@task
def windsurf_plan_quality() -> Task:
    return Task(
        dataset=load_capture_dataset(),
        solver=return_captured_output(),
        scorer=plan_quality(),
    )
