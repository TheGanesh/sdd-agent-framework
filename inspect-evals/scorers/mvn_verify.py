"""Sandbox-only scorer: runs `mvn verify` after the agent finishes.

Used in Stage C alongside the deterministic scorers. Returns 1.0 if the
agent's edits leave the build green, 0.0 otherwise. This is the strongest
possible signal of code correctness short of a human reviewer.

Requires the Task to declare a Docker sandbox.
"""

from __future__ import annotations

from inspect_ai.scorer import Score, Scorer, Target, accuracy, mean, scorer
from inspect_ai.solver import TaskState
from inspect_ai.util import sandbox


@scorer(metrics=[accuracy(), mean()])
def mvn_verify(timeout: int = 600) -> Scorer:
    async def score(state: TaskState, target: Target) -> Score:
        result = await sandbox().exec(
            ["bash", "-lc", "cd /work && mvn -f app/pom.xml -B -q verify"],
            timeout=timeout,
        )
        passed = result.returncode == 0
        return Score(
            value=1.0 if passed else 0.0,
            answer="PASS" if passed else "FAIL",
            explanation=(
                "mvn verify succeeded"
                if passed
                else f"mvn verify failed (exit {result.returncode}). "
                f"Tail of stderr: {result.stderr[-500:]}"
            ),
            metadata={
                "returncode": result.returncode,
                "stdout_tail": result.stdout[-500:],
                "stderr_tail": result.stderr[-500:],
            },
        )

    return score
