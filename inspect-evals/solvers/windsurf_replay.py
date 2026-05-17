"""Stage B: replay the Windsurf slash-command prompts as Inspect Solvers.

Instead of capturing manual /plan outputs (Stage A), we extract the *same
prompts* the Windsurf slash commands send to the model and re-run them
inside Inspect AI. This is a fully-automated eval that exercises the
prompts themselves.

To adapt this for your real Windsurf workflow:
  1. Locate the prompt files in your Windsurf config.
  2. Replace the constants below (or load from files) with the real prompts.
  3. Keep the chain structure — planner output feeds the implementor input.
"""

from __future__ import annotations

from pathlib import Path

from inspect_ai.solver import (
    Generate,
    Solver,
    TaskState,
    chain,
    generate,
    solver,
    system_message,
)

ROOT = Path(__file__).resolve().parents[2]
PLANNER_PROMPT = (ROOT / "agent" / "scaffolding" / "planner.md").read_text()
IMPLEMENTOR_PROMPT = (ROOT / "agent" / "scaffolding" / "implementor.md").read_text()
SPEC_TEMPLATE = (ROOT / "sdd" / "templates" / "spec.md").read_text()
SPRING_CONVENTIONS = (ROOT / "agent" / "context" / "spring-boot-conventions.md").read_text()
DOMAIN_GLOSSARY = (ROOT / "agent" / "context" / "domain-glossary.md").read_text()
COMPLIANCE_RULES = (ROOT / "agent" / "context" / "compliance-rules.md").read_text()

_PLANNER_SYSTEM = f"""{PLANNER_PROMPT}

---
## Reference: Spec Template
{SPEC_TEMPLATE}

---
## Reference: Spring Boot Conventions
{SPRING_CONVENTIONS}

---
## Reference: Domain Glossary
{DOMAIN_GLOSSARY}

---
## Reference: Compliance Rules
{COMPLIANCE_RULES}
"""

_IMPLEMENTOR_SYSTEM = f"""{IMPLEMENTOR_PROMPT}

---
## Reference: Spring Boot Conventions
{SPRING_CONVENTIONS}
"""


@solver
def windsurf_planner_solver() -> Solver:
    """Replays the /plan slash command: JIRA story → SDD spec."""
    return chain(
        system_message(_PLANNER_SYSTEM),
        generate(),
    )


@solver
def feed_plan_to_implementor() -> Solver:
    """After the planner runs, swap the user prompt with the plan so the
    implementor sees: 'Implement this approved spec: <plan>'.
    """

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        plan = state.output.completion or ""
        state.user_prompt.text = (
            "Implement the approved spec below. Produce a single unified diff "
            "patch (no prose) covering all files in the Task Breakdown.\n\n"
            "## Approved Spec\n\n"
            f"{plan}\n"
        )
        return state

    return solve


@solver
def windsurf_full_replay_solver() -> Solver:
    """Stage B end-to-end: /plan then /implement, chained.

    Final state.output.completion = the implementor's unified-diff patch.
    Suitable for code_quality + review_readiness scorers.
    """
    return chain(
        system_message(_PLANNER_SYSTEM),
        generate(),
        feed_plan_to_implementor(),
        system_message(_IMPLEMENTOR_SYSTEM),
        generate(),
    )
