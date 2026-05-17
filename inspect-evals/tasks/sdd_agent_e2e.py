"""Stage C: full agent eval in a Docker sandbox.

The agent runs end-to-end against each golden story inside a sandbox that
contains JDK 17 + Maven + git. The final unified diff is graded by all the
deterministic scorers AND the mvn_verify scorer which actually runs the
build inside the sandbox.

    inspect eval inspect-evals/tasks/sdd_agent_e2e.py \\
        --model anthropic/claude-opus-4-7 \\
        --sandbox docker

Requirements: Docker must be running on the host.
"""

from __future__ import annotations

from pathlib import Path

from inspect_ai import Task, task

from dataset import load_golden_dataset
from scorers import code_quality, mvn_verify, plan_quality, review_readiness
from solvers.sdd_agent import sdd_agent_solver

_SANDBOX_COMPOSE = (
    Path(__file__).resolve().parents[1] / "sandbox" / "compose.yaml"
)


@task
def sdd_agent_e2e() -> Task:
    return Task(
        dataset=load_golden_dataset(),
        solver=sdd_agent_solver(max_messages=30),
        scorer=[
            plan_quality(),
            code_quality(),
            review_readiness(),
            mvn_verify(timeout=600),
        ],
        sandbox=("docker", str(_SANDBOX_COMPOSE)),
    )
