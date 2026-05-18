"""Stage C: autonomous agent eval.

Wraps the Planner → Implementor → Verifier loop as an Inspect AI Solver that
runs inside a Docker sandbox. The agent has bash access to a working copy of
the repo and is graded by reading back the resulting git diff.

This is the production-grade end-state. Requires Docker on the host running
`inspect eval`.
"""

from __future__ import annotations

from pathlib import Path

from inspect_ai.solver import Generate, Solver, TaskState, basic_agent, chain, solver, system_message
from inspect_ai.tool import bash
from inspect_ai.util import sandbox

ROOT = Path(__file__).resolve().parents[2]
PLANNER_PROMPT = (ROOT / "agent" / "scaffolding" / "planner.md").read_text()
IMPLEMENTOR_PROMPT = (ROOT / "agent" / "scaffolding" / "implementor.md").read_text()
SPEC_TEMPLATE = (ROOT / "sdd" / "templates" / "spec.md").read_text()
SPRING_CONVENTIONS = (
    ROOT / "agent" / "context" / "spring-boot-conventions.md"
).read_text()
COMPLIANCE_RULES = (ROOT / "agent" / "context" / "compliance-rules.md").read_text()


_AGENT_SYSTEM = f"""You are an autonomous developer agent.

You have bash access in a sandbox containing a working copy of the Commerce API
repo under /work. Your task is to take a JIRA story (provided as the user
message) and produce a PR-ready code change.

Workflow:
1. Read relevant files first (use `cat` and `ls`).
2. Plan internally using the spec template format.
3. Implement file edits via bash (e.g. `cat > path <<'EOF' ... EOF` or sed).
4. Run `cd /work && mvn -f app/pom.xml -B verify`.
5. If green, produce a unified diff: `cd /work && git diff` — this diff is
   your final answer. Stop after that.

Hard rules:
- Stay inside the spec's Task Breakdown. Do not refactor outside it.
- Never delete or @Disable a pre-existing test.
- Never add a dependency that was not in the spec.
- When you are done, call submit() with the unified diff as your answer.

---
## Planner reference (your internal planning style)
{PLANNER_PROMPT}

---
## Implementor reference (your editing style)
{IMPLEMENTOR_PROMPT}

---
## Spec template
{SPEC_TEMPLATE}

---
## Spring Boot conventions
{SPRING_CONVENTIONS}

---
## Compliance rules
{COMPLIANCE_RULES}
"""


@solver
def checkout_base_state() -> Solver:
    """BEFORE the agent runs, check out the codebase at the story's base_commit.

    This is how we avoid base-state divergence: each story's rubric pins a
    `base_commit` (a SHA from immediately before that ticket's fix was merged).
    The sandbox starts from main, then resets to base_commit so the agent
    sees the pre-fix world.

    Without this step, evaluating against main would silently produce empty
    diffs and meaningless scores for any ticket whose fix is already shipped.
    """

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        base_commit = (state.metadata.get("rubric") or {}).get("base_commit")
        if not base_commit or base_commit.startswith("PRE-"):
            # Placeholder commit (or missing) — log a warning but proceed.
            # In production every golden carries a real SHA.
            return state
        await sandbox().exec(
            ["bash", "-lc", f"cd /work && git fetch --all --quiet && git checkout --quiet {base_commit}"],
            timeout=60,
        )
        return state

    return solve


def sdd_agent_solver(max_messages: int = 30) -> Solver:
    """Stage C agent: per-story base_commit checkout → basic_agent w/ bash.

    The agent has bash() in a Docker sandbox already initialised at the
    correct pre-fix snapshot for this story. The submission is the unified
    diff it produces. Scorers receive that diff as state.output.completion.
    """
    return chain(
        checkout_base_state(),
        basic_agent(
            init=system_message(_AGENT_SYSTEM),
            tools=[bash(timeout=180)],
            max_messages=max_messages,
        ),
    )
