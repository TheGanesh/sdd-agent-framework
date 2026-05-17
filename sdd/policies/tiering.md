# SDD Tiering Policy

The single biggest failure mode of SDD adoption is "spec theater" — applying the heavy ceremony to every ticket, including trivial ones, until developers route around the process. This document tells the Planner agent (and humans) when to use the **Lightweight** path vs the **Full SDD** path.

## Decision rule

| Signal | Lightweight | Full SDD |
|---|---|---|
| Files touched | ≤ 1 | ≥ 2 |
| LOC delta (rough) | ≤ 50 | > 50 |
| Public API change | No | Yes |
| Database / schema change | No | Yes |
| Cross-service coordination | No | Yes |
| Touches CPNI / payments / auth code paths | — | **Always Full SDD, no exceptions** |
| New endpoint | — | **Always Full SDD** |

If **any** "Full SDD" cell applies, use Full SDD. Otherwise, Lightweight.

## Lightweight path

1. Planner produces a one-paragraph spec posted as a JIRA comment:
   > "This change updates X in `Foo.java` to do Y. AC1 is verified by `FooTest#testY`. No new dependencies, no schema changes."
2. Implementor opens a PR.
3. Verifier runs deterministic checks only (compile, tests, SonarQube delta).
4. Human reviews the PR diff (no separate spec review).

## Full SDD path

1. Planner produces a complete six-section spec (`sdd/templates/spec.md`).
2. Spec is posted to JIRA and **must be approved by a human** before the Implementor runs.
3. Implementor opens a PR linking back to the approved spec.
4. Verifier runs full review: deterministic checks + LLM-judge against rubric + posts a self-review comment on the PR.
5. Human reviewer approves PR.

## Tickets that must always go through Full SDD

- Anything touching `*.security.*`, `*.payment.*`, `*.compliance.*` packages.
- Anything that changes a `@RestController` method signature.
- Anything that changes a JPA entity (`@Entity`).
- Anything that changes `application.yml` outside of trivial value tweaks.

## Tickets that should never go through the agent (yet)

- Production incidents (oncall response).
- Anything requiring negotiation with another team.
- Architectural changes (ADRs).

These come back to the agent after a human has produced the design.
