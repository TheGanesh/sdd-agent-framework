"""Stage C: autonomous agent eval.

Wraps the Planner → Implementor → Verifier loop as an Inspect AI Solver that
runs inside a Docker sandbox. The agent has bash access to a working copy of
the repo and is graded by reading back the resulting git diff.

This is the production-grade end-state. Requires Docker on the host running
`inspect eval`.
"""

from __future__ import annotations

from pathlib import Path

from inspect_ai.solver import Solver, basic_agent, system_message
from inspect_ai.tool import bash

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


def sdd_agent_solver(max_messages: int = 30) -> Solver:
    """Inspect AI `basic_agent` configured for the SDD use case.

    The agent has bash() in a Docker sandbox. The submission is the unified
    diff it produces. Scorers receive that diff as state.output.completion.
    """
    return basic_agent(
        init=system_message(_AGENT_SYSTEM),
        tools=[bash(timeout=180)],
        max_messages=max_messages,
    )
