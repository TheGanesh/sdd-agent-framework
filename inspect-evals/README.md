# inspect-evals — Inspect AI Evaluation Suite

Production-grade eval harness for the Commerce API SDD agent + Windsurf workflows, built on [Inspect AI](https://inspect.aisi.org.uk/) (UK AI Safety Institute, MIT-licensed).

> **Companion to [../eval/](../eval/) (the hand-rolled Python runner).** Keep both: `eval/` is for learning ([../docs/01-START-HERE.md](../docs/01-START-HERE.md)); `inspect-evals/` is the production path.

## Install

```bash
cd /Users/ganesh/Ideas/sdd-agent-framework
python3 -m venv .venv
source .venv/bin/activate
pip install -e ./inspect-evals
export ANTHROPIC_API_KEY=sk-ant-...
```

## Quick start

```bash
# Hello world — confirms install
inspect eval inspect-evals/tasks/hello_world.py --model anthropic/claude-opus-4-7

# Stage A — plan-quality eval over the existing golden tickets
inspect eval inspect-evals/tasks/windsurf_plan_quality.py --model anthropic/claude-opus-4-7

# Stage B — full replay (planner + implementor as Solver chain)
inspect eval inspect-evals/tasks/windsurf_replay.py --model anthropic/claude-opus-4-7

# Browse results in the auto-launched web UI
inspect view
```

## Layout

```
inspect-evals/
├── pyproject.toml                  Inspect AI deps
├── tasks/
│   ├── hello_world.py              Stage 0: confirm install
│   ├── windsurf_plan_quality.py    Stage A: plan-quality only
│   ├── windsurf_replay.py          Stage B: planner + implementor replay
│   └── sdd_agent_e2e.py            Stage C: full agent in sandbox
├── solvers/
│   ├── windsurf_replay.py          Replays the Windsurf /plan + /implement prompts as a chain
│   └── sdd_agent.py                Wraps the autonomous agent (basic_agent + tools)
├── scorers/
│   ├── plan_quality.py             Ports score_plan() from ../eval/runners/run_eval.py
│   ├── code_quality.py             Ports score_code()
│   └── review_readiness.py         Ports score_review()
├── dataset/
│   ├── loader.py                   Reads ../eval/golden/COMM-*/ → Inspect Samples
│   └── captures/                   Stage A: manual capture fixtures (per ticket)
├── sandbox/
│   └── Dockerfile                  JDK 17 + Maven for Stage C sandbox
├── compare_to_baseline.py          CI helper: fails build on regression
└── baselines/
    └── current.json                Promoted scorecard (committed)
```

## Keeping manual & agent comparable

The whole framework is built around one contract: the **dataset and scorers are shared across all three modes** (manual capture / replay / autonomous agent). Only the Solver swaps. That's what lets you ask "does the agent match or beat the human-Windsurf workflow on this ticket class?" with real data.

Run all three side-by-side:
```bash
inspect eval inspect-evals/tasks/windsurf_plan_quality.py --log-dir inspect-evals/logs/manual
inspect eval inspect-evals/tasks/windsurf_replay.py        --log-dir inspect-evals/logs/replay
inspect eval inspect-evals/tasks/sdd_agent_e2e.py --sandbox docker --log-dir inspect-evals/logs/agent

python3 inspect-evals/compare_modes.py \
    --manual inspect-evals/logs/manual \
    --replay inspect-evals/logs/replay \
    --agent  inspect-evals/logs/agent
```

The promotion-decision workflow is documented in [../docs/03-MANUAL-TO-AGENT-CONSISTENCY.md](../docs/03-MANUAL-TO-AGENT-CONSISTENCY.md).

## The three stages (see [../docs/02-INSPECT-AI-PRIMER.md](../docs/02-INSPECT-AI-PRIMER.md) for the beginner walkthrough)

| Stage | When you use it | What it evaluates |
|---|---|---|
| **A. Capture-and-grade** | Today — works even though Windsurf is IDE-only | Outputs you manually paste in from real `/plan` runs |
| **B. Replay** | When you've extracted your slash-command prompts | The prompts themselves, re-run via Inspect AI's `generate()` |
| **C. Agent eval** | When the autonomous agent is buildable | Full Planner → Implementor → Verifier loop in a Docker sandbox |

All three share the **same dataset, same scorers** — only the Solver changes.
