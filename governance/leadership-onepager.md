# Commerce API SDD Agent — One-Pager for Leadership

## What we're building
An autonomous developer agent that converts a JIRA story into a production-ready pull request, following our existing Spec-Driven Development (SDD) workflow. The agent reuses the Windsurf SDD workflows the team already authored — it doesn't replace them, it orchestrates them.

## Why now
- AI-generated code is ~42% of global code in 2026; enterprises that don't measure it ship 2.4× more incidents per PR.
- We have the SDD workflows, the toolchain (JIRA, Bitbucket, Jenkins, SonarQube), and a clear initial codebase (Commerce API). The missing piece is the **measurement and governance layer** that turns AI-assisted work into a defensible engineering program.

## The four pillars
1. **Eval harness with regression suite** — a curated set of golden JIRA stories with frozen "good answers." Every change to agent prompts, model, or scaffolding is scored against it and compared to the previous baseline. Industry-standard pattern (SWE-Bench Pro).
2. **Production telemetry** — AI-specific metrics (PR acceptance rate, AI code retention, AI code share, rework hours, incidents per AI PR) wired into the existing dashboard alongside DORA. No new tooling.
3. **SDD process upgrades** — six-section spec template, tiered rigor (lightweight vs full), multi-agent verification (Planner / Implementor / Verifier as separate agents).
4. **Toolchain integration & governance** — agent's PRs flow through existing Jenkins/SonarQube gates plus stricter "AI PR" gates (CPNI/PCI lint, scope check, regression-eval gate, audit log).

## Phased plan (24 weeks)
| Phase | Weeks | What ships |
|---|---|---|
| 1 — Eval foundation | 4–6 | 30–50 golden stories, scorecard you can re-run on demand |
| 2 — Production telemetry | 4–6 (parallel with P1) | Single dashboard with AI metrics + DORA |
| 3 — Autonomous Planner/Implementor/Verifier | 6–8 | Agent runs end-to-end on bug + feature ticket classes |
| 4 — Expand & continuously improve | ongoing | More ticket classes; PR acceptance rate trending to 60% |

## What success looks like (12-month targets)
- PR acceptance rate ≥ 60% (industry top-quartile is 75%).
- AI code share in 25–40% sustainable band.
- Code retention (30d) ≥ 85%.
- **No rise** in incidents per PR vs the human baseline.
- Net Trust Score (developer survey) ≥ 7/10.

## What this does NOT do
- It does not replace human reviewers; humans approve every merge.
- It does not touch payment-package code (PCI-protected, manual-only).
- It does not generate code outside an approved spec.

## Cost / risk model (orders of magnitude — to be refined)
- Eval harness build: ~2 engineer-quarters.
- Production telemetry build: ~1 engineer-quarter.
- Agent scaffold + multi-agent loop: ~2 engineer-quarters.
- Ongoing eval / context maintenance: ~0.5 engineer per quarter.
- Model spend: a function of ticket volume × tokens; budget for a 10x range while we tune.

## What we ask of leadership
- Approval to proceed with Phase 1 (eval harness) and Phase 2 (telemetry) in parallel.
- A standing 30-min biweekly review of the metrics dashboard once Phase 2 ships — that meeting is the program's steering wheel.
- A named compliance/security partner from week 1, not week 12.
