"""Stage B: fully automated replay of the Windsurf workflow.

Runs the planner Solver against every golden story, then chains the
implementor Solver, and scores the final diff with all three deterministic
scorers (plan, code, review).

    inspect eval inspect-evals/tasks/windsurf_replay.py --model anthropic/claude-opus-4-7
    inspect view
"""

from __future__ import annotations

from inspect_ai import Task, task

from dataset import load_golden_dataset
from scorers import code_quality, plan_quality, review_readiness
from solvers import windsurf_full_replay_solver


@task
def windsurf_replay() -> Task:
    return Task(
        dataset=load_golden_dataset(),
        solver=windsurf_full_replay_solver(),
        scorer=[plan_quality(), code_quality(), review_readiness()],
    )
