# 03 — Manual → Agent Consistency

> **Reading path:** chapter **3 of 3**. ← Previous: [02-INSPECT-AI-PRIMER.md](02-INSPECT-AI-PRIMER.md). Next → [governance/leadership-onepager.md](../governance/leadership-onepager.md) (the AT&T rollout story).
>
> This doc answers the next question the first two raise: **"How do I make sure the agent and the manual Windsurf workflow are graded by the same rules so I can compare them fairly?"**

~30 minutes. Eight chapters. Ends with a runnable side-by-side comparison.

---

## Chapter 0 — Why "consistency" is the whole point

You're going to operate in **two modes for a while** — possibly forever for some ticket classes:

- **Manual mode**: a human triggers `/plan` and `/implement` in the Windsurf IDE.
- **Agent mode**: the autonomous agent does it end-to-end with no human in the loop.

The temptation is to evaluate each mode with whatever measurement happens to be convenient. Don't. The minute the rubrics drift between modes, you lose the ability to ask the only question that matters:

> "On this ticket class, does the agent match or beat the human-Windsurf workflow?"

That's the promotion question. Without a clean, apples-to-apples answer, you can't responsibly promote a ticket class from "humans use Windsurf" to "agent ships PRs." Industry data backs this up: teams that flip to autonomous agents without a consistent baseline see incident rates rise 2× because they had no early-warning system.

**Java analogy.** Imagine refactoring a service from synchronous to async. You wouldn't accept "the new version's tests pass" — you'd want **the same tests** to pass on both implementations. Same idea here.

> **Mental model check:** if your manual scorers grade "AC coverage" but your agent scorers only grade "tests pass", what question can you no longer answer? (Answer: whether the agent understood the requirement, vs whether it just made the build green by accident.)

---

## Chapter 1 — The consistency contract (what stays the same, what changes)

The framework is designed around one strict contract. Memorize this — it's the whole design.

| Component | Manual | Replay | Agent | Status |
|---|---|---|---|---|
| **Dataset** (the golden tickets) | `load_capture_dataset()` | `load_golden_dataset()` | `load_golden_dataset()` | **Same goldens** |
| **Scorers** (the grading rules) | `plan_quality` | `plan_quality, code_quality, review_readiness` | All four including `mvn_verify` | **Same scorer definitions** |
| **Model** (the LLM) | (n/a — human used the IDE) | `claude-opus-4-7` | `claude-opus-4-7` | **Pin the same model** |
| **Solver** (the thing being evaluated) | `return_captured_output()` | `windsurf_full_replay_solver()` | `sdd_agent_solver()` | **Changes per mode — this is the point** |

The Dataset and Scorers being identical is what lets you compare modes apples-to-apples. The Solver being different is what lets you compare *different ways of producing the output*.

Scorers vary slightly per mode because the modes produce different artifacts:
- Manual mode produces only a **spec** (the human ran `/plan` then stopped) → only `plan_quality` applies.
- Replay mode produces a **spec + diff** → `plan_quality + code_quality + review_readiness`.
- Agent mode produces **spec + diff + runs `mvn verify`** → all four scorers.

This is OK as long as the scorers that *are* shared across modes (e.g. `plan_quality` runs in all three) are byte-for-byte identical. They are — they all live in [inspect-evals/scorers/](../inspect-evals/scorers/) and are imported by name into each Task.

> **Mental model check:** what would break the contract? (Answer: forking a scorer to be "agent-specific". The instant you do that, the comparison stops being meaningful.)

---

## Chapter 2 — The three modes, in one picture

```
                            ┌──────────────────────────────┐
   eval/golden/COMM-101/    │                              │
   eval/golden/COMM-102/  ──┤   SAME DATASET (15-20 goldens) ──┐
   eval/golden/COMM-103/    │                              │   │
                            └──────────────────────────────┘   │
                                                               │
       ┌───────────────────────────────────────────────────────┤
       │                                                       │
       ▼                       ▼                               ▼
  ┌─────────┐            ┌──────────┐                 ┌────────────────┐
  │ MANUAL  │            │  REPLAY  │                 │     AGENT      │
  │ (Stage  │            │ (Stage B)│                 │   (Stage C)    │
  │   A)    │            │          │                 │                │
  ├─────────┤            ├──────────┤                 ├────────────────┤
  │ Solver: │            │ Solver:  │                 │ Solver:        │
  │ return_ │            │ planner +│                 │ basic_agent +  │
  │ captured│            │ implement│                 │ bash + Docker  │
  │ _output │            │ chain    │                 │ sandbox        │
  └────┬────┘            └────┬─────┘                 └───────┬────────┘
       │                      │                               │
       ▼                      ▼                               ▼
  ┌───────────────────────────────────────────────────────────────┐
  │           SAME SCORERS (plan / code / review / mvn)           │
  └───────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
                       ┌──────────────────────┐
                       │   compare_modes.py   │
                       │  → side-by-side table│
                       │  → promotion verdict │
                       └──────────────────────┘
```

**The whole point**: dataset and scorers fan-in from all three modes. The comparison utility fans-out into the single decision you need: should you promote this ticket class to the agent?

---

## Chapter 3 — Run all three modes (the hands-on chapter)

This is where consistency stops being theory.

### Step 1 — set up per-mode log directories
```bash
cd /Users/ganesh/Ideas/sdd-agent-framework
mkdir -p inspect-evals/logs/{manual,replay,agent}
```

### Step 2 — run each mode
```bash
source .venv/bin/activate
export ANTHROPIC_API_KEY=sk-ant-...

# Mode 1: manual (assumes captures exist under dataset/captures/)
inspect eval inspect-evals/tasks/windsurf_plan_quality.py \
    --model anthropic/claude-opus-4-7 \
    --log-dir inspect-evals/logs/manual

# Mode 2: replay (fully automated planner+implementor chain)
inspect eval inspect-evals/tasks/windsurf_replay.py \
    --model anthropic/claude-opus-4-7 \
    --log-dir inspect-evals/logs/replay

# Mode 3: agent (requires Docker running)
inspect eval inspect-evals/tasks/sdd_agent_e2e.py \
    --model anthropic/claude-opus-4-7 \
    --sandbox docker \
    --log-dir inspect-evals/logs/agent
```

### Step 3 — compare side-by-side
```bash
python3 inspect-evals/compare_modes.py \
    --manual inspect-evals/logs/manual \
    --replay inspect-evals/logs/replay \
    --agent  inspect-evals/logs/agent
```

You'll get three tables in the terminal:

1. **Per-sample table** — every (sample × scorer) cell across all modes with the delta vs manual.
2. **Per-scorer averages** — the headline numbers per mode.
3. **Promotion verdict** — a per-scorer PASS/FAIL on the question "does agent ≥ manual?".

> **Mental model check:** if you ran the same agent twice (same prompts, same model, same goldens), would scores be exactly identical? (Answer: probably not — LLMs are non-deterministic by default. Use the `--seed` flag on `inspect eval` to reduce variance, or run each mode 3× and average. Inspect AI logs are designed for this.)

---

## Chapter 4 — The promotion decision workflow

This is the most important chapter. Run it as a checklist whenever you're considering moving a ticket class from manual to agent.

### Promotion checklist (each item must be a YES)

1. **Dataset slice**: do you have ≥ 5 goldens of this specific ticket class (e.g., "bug fixes touching ≤ 2 files")?
2. **Scorer parity**: are all four scorers active in both modes for this comparison? (`mvn_verify` doesn't apply to manual mode, but the other three must.)
3. **Model parity**: did manual mode use the same model as agent mode? (If the human used Claude Opus in Windsurf and the agent uses the same in the sandbox, ✅.)
4. **Per-sample win**: agent ≥ manual on ≥ 95% of samples in this class?
5. **Aggregate win**: agent's mean score ≥ manual's mean score on every scorer?
6. **Compliance non-regression**: `review_readiness` never drops (zero tolerance on CPNI/PCI patterns).
7. **Build gate**: `mvn_verify` passes on ≥ 95% of agent runs in this class?

If all seven pass, you have the data to promote the ticket class. If any fails, the data tells you exactly what to fix before promotion (a particular sample, a specific scorer, a recurring failure type — all visible in Inspect View).

### How to present this to leadership

Use the output of `compare_modes.py` as the primary artifact. The "promotion verdict" section answers "should we?" in three lines. The per-scorer averages answer "by how much?". The per-sample table answers "where are the surprises?".

**Java analogy.** This is the equivalent of "we want to switch from Tomcat to Netty for this service — here are the load-test results side by side, here's the latency p99, here's the error rate, the new stack wins on every metric, ship it."

---

## Chapter 5 — The five pitfalls that break consistency

These are the failure modes I see most often in the field:

### Pitfall 1 — "Different model per mode"
You eval the manual workflow with Opus, but the agent runs on Sonnet for cost reasons. **The numbers are not comparable.** Either run both on the same model when measuring, or run the comparison once per model.

**Fix**: pin the model in each Task with `model="anthropic/claude-opus-4-7"` so it's not overridable by the `--model` flag. Use the flag only for ad-hoc experimentation.

### Pitfall 2 — "Forked scorers"
Someone adds an "agent-specific" check to `code_quality.py` because the agent makes a particular mistake the manual flow doesn't. Now manual and agent are graded by different rules.

**Fix**: scorers are immutable per release. If you discover a new check, add it to the *shared* scorer so it applies to all modes. If it's truly mode-specific (rare), make it a separate scorer with a different name, and the comparison utility will show "N/A" for the mode it doesn't apply to.

### Pitfall 3 — "Stale captures"
Manual captures were taken 6 months ago. Meanwhile your Windsurf `/plan` prompt has been updated 5 times. Manual scores are about the OLD prompt, not the current one.

**Fix**: re-capture every quarter, or use Stage B (replay) as your "manual equivalent" once the prompt is stable enough to re-run programmatically.

### Pitfall 4 — "LLM-judge drift"
If you add a model-graded scorer (Chapter 9 of the primer), it can drift over time as the judge model changes underneath you.

**Fix**: pin the judge model. Sample 10–20% of judge scores against humans monthly. If drift exceeds 0.1 on average, recalibrate.

### Pitfall 5 — "Cherry-picking the dataset"
You exclude the 3 goldens the agent fails and report agent ≥ manual on the remaining 12. Leadership approves promotion. Production breaks on the 4th week when those ticket types arrive.

**Fix**: the golden dataset is the dataset. You don't exclude failures — you fix them. If a class of goldens genuinely doesn't fit the agent, mark that ticket class as "not yet eligible for agent" and exclude it from the comparison *and* the promotion.

> **Mental model check:** which of these pitfalls is most insidious? (Argument for: forked scorers — the harm is silent, the metrics keep going up, and you don't notice until production tells you.)

---

## Chapter 6 — When manual mode goes away (and when it doesn't)

A common misconception: "once the agent is good enough, we delete manual mode."

Mostly wrong. Here's the right framing:

- **Stage A (manual capture) goes away** once you trust the replay solver to faithfully reproduce what humans do in the IDE. That's usually 2–3 months in.
- **Stage B (replay) stays forever.** It's your control measurement. Even after the agent ships, you want to know "what would the underlying prompts produce without the agent's tool-use loop?" — because if Stage B beats Stage C, your agent is hurting more than helping.
- **Stage C (agent) is what you actually ship.** It's the production code path.

So the steady state is: **replay + agent both run on every prompt/model change**, manual is captured occasionally as a sanity check (especially for new ticket classes where you haven't built the replay solver yet).

```
Time →
Month 1: Manual (A) ┊ Replay (B) ┊  -            ┊ Curate goldens
Month 3: Manual (A) ┊ Replay (B) ┊ Agent (C)     ┊ Tune agent until C ≥ B
Month 6:      -     ┊ Replay (B) ┊ Agent (C)     ┊ Production rollout
Month 12:     -     ┊ Replay (B) ┊ Agent (C)     ┊ Add new ticket classes
```

> **Mental model check:** if agent (C) and replay (B) diverge after months of being roughly equal, what does that tell you? (Answer: something changed in the agent's scaffolding — its tool use, its multi-turn loop, its sandboxing — because the underlying prompts are unchanged in B. The divergence is your debugging signal.)

---

## Chapter 7 — Wiring this into CI

The promotion decision is one-shot. Daily life is regression-protection. Here's how the same comparison powers CI gates.

**In CI on every PR that touches the agent or prompts:**
```bash
# Run agent eval, compare to its own baseline
inspect eval inspect-evals/tasks/sdd_agent_e2e.py \
    --model anthropic/claude-opus-4-7 \
    --sandbox docker \
    --log-dir inspect-evals/logs/agent
python3 inspect-evals/compare_to_baseline.py \
    inspect-evals/logs/agent inspect-evals/baselines/agent.json
```

**On a nightly schedule, run all three modes and compare:**
```bash
# Same three eval commands as Chapter 3, then:
python3 inspect-evals/compare_modes.py \
    --manual inspect-evals/logs/manual \
    --replay inspect-evals/logs/replay \
    --agent  inspect-evals/logs/agent
```

Pipe the output to Slack / email / dashboard. The day the agent stops beating manual on any scorer, you want to know within 24 hours.

The three baseline files under `inspect-evals/baselines/` (`manual.json`, `replay.json`, `agent.json`) are committed to source control. Promotion = updating the corresponding baseline. Anyone reading git history can see when each mode's bar was raised.

> **Mental model check:** which baseline is the most important to protect against regression? (Answer: `agent.json` — because that's what ships. But the comparison to `manual.json` is what tells you whether the agent is *still earning its keep* vs being net-negative.)

---

## Chapter 8 — What you should be able to do now

You've finished the third walkthrough. The full self-check:

- [ ] State the consistency contract from memory (same dataset, same scorers, different solver).
- [ ] Name which of the three modes you'd run for: a new ticket class / a prompt change / a model upgrade / a nightly check.
- [ ] Run all three modes locally and produce a side-by-side comparison.
- [ ] Walk through the 7-item promotion checklist on a sample report.
- [ ] Name the five consistency pitfalls and the fix for each.
- [ ] Explain why Stage B (replay) stays forever even after the agent ships.

When you can do all six, you can defend any "should we promote?" question with data.

---

## Cheat sheet

```bash
# Run all three modes into separate log dirs
inspect eval inspect-evals/tasks/windsurf_plan_quality.py --log-dir inspect-evals/logs/manual
inspect eval inspect-evals/tasks/windsurf_replay.py        --log-dir inspect-evals/logs/replay
inspect eval inspect-evals/tasks/sdd_agent_e2e.py --sandbox docker --log-dir inspect-evals/logs/agent

# Side-by-side comparison + promotion verdict
python3 inspect-evals/compare_modes.py \
    --manual inspect-evals/logs/manual \
    --replay inspect-evals/logs/replay \
    --agent  inspect-evals/logs/agent

# Regression-check a single mode vs its own committed baseline
python3 inspect-evals/compare_to_baseline.py inspect-evals/logs/agent inspect-evals/baselines/agent.json

# Promote a baseline after verifying improvement is intentional
python3 inspect-evals/compare_to_baseline.py inspect-evals/logs/agent inspect-evals/baselines/agent.json --promote
```

---

## How this doc relates to the others

```
01-START-HERE.md                — concepts via the hand-rolled Python runner
02-INSPECT-AI-PRIMER.md         — the same concepts realised in Inspect AI
03-MANUAL-TO-AGENT-CONSISTENCY  — how to keep manual + agent comparable (← you are here)
```

Read in order; each builds on the previous. The framework's value compounds only when all three loops (one-ticket / agent-improvement / program-health) operate against a **single, consistent measurement surface** — which is what these three walkthroughs together teach you to build.

---

## ▶ Next: [governance/leadership-onepager.md](../governance/leadership-onepager.md)

You've finished the three-chapter guided path. The next step is **bringing this to AT&T**. The leadership one-pager is the 1-page summary you'd give your manager to get approval. Then dig into [metrics/definitions.md](../metrics/definitions.md) for the dashboard formulas and [governance/audit-schema.md](../governance/audit-schema.md) for the compliance trail.
