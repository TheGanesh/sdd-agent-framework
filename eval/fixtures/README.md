# eval/fixtures/ — What the agent produced

> Common point of confusion: **this folder is DEMO data.** In production, every file in here is overwritten on every agent run.

## Static or dynamic?

| Folder | In this demo | In real use |
|---|---|---|
| [../golden/](../golden/) | **Static.** Hand-curated test cases. Frozen "right answers." | Same — still static. |
| **`fixtures/` (this folder)** | **Static.** Pre-baked agent outputs so you can see scoring without an agent. | **Dynamic.** Replaced every time the agent runs. |

## What each file represents

Per ticket (e.g. `COMM-101/`):

| File | Means |
|---|---|
| `agent_spec.md` | What the Planner agent produced for this JIRA story |
| `agent_diff.patch` | What the Implementor agent produced (the candidate code change) |

The runner ([../runners/run_eval.py](../runners/run_eval.py)) loads these alongside the matching `golden/COMM-XXX/*` files, compares them, and scores.

## Why pre-baked fixtures in the demo

So you can experience the scorer's behaviour without:
- An LLM API key
- A running agent process
- The cost / time of three real agent runs

The three fixtures are deliberately seeded with different flaws:
- **COMM-101**: clean pass — matches the golden → 100/100
- **COMM-102**: missing a `@WebMvcTest` file → caught by `code_quality`
- **COMM-103**: scope creep (also added a 5G check that belongs to COMM-101) → caught by `code_quality` and `review_readiness`

## Important: base-state divergence

The eval only makes sense when the agent operates against a codebase **without** the fix yet. Once a ticket's fix is merged into `app/`, that ticket's eval becomes invalid — the agent will see "already done" and produce an empty diff.

**Always validate before scoring**:
```bash
python3 eval/utils/prepare_base_state.py --story COMM-XXX --strategy verify-only
```

This is solved in production by per-story `base_commit` pinning (the rubrics already carry the field). See Chapter 4 of [docs/01-START-HERE.md](../../docs/01-START-HERE.md) for the full explanation.

## To simulate "the agent improved" or "the agent regressed"

Use [`../mock_agent.py`](../mock_agent.py) — it's a stand-in for the real AI agent. It writes fixtures into this folder based on a `--version` flag, so you can watch the runner's scores move:

```bash
python3 eval/mock_agent.py --version good      # → all scores hit 100
python3 eval/runners/run_eval.py

python3 eval/mock_agent.py --version buggy     # → code_quality column drops
python3 eval/runners/run_eval.py

python3 eval/mock_agent.py --version creep     # → review_readiness drops
python3 eval/runners/run_eval.py

python3 eval/mock_agent.py --version demo      # → restore the original pedagogical mix
```

**The point**: same goldens, same scorer code, only the fixture changes — and the scores move. That movement IS the quality signal. In production the mock is replaced by a real LLM-powered agent and the same loop runs.

## In production this folder doesn't even need to exist as files

The agent runtime can pipe its output straight into the scorer process — no on-disk fixture required. This demo materialises them as files purely for inspectability (and so this directory listing actually has something to show).
