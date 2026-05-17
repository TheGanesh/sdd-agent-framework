# 02 — Inspect AI Primer

> **Reading path:** chapter **2 of 3**. ← Previous: [01-START-HERE.md](01-START-HERE.md). Next → [03-MANUAL-TO-AGENT-CONSISTENCY.md](03-MANUAL-TO-AGENT-CONSISTENCY.md).
>
> [01-START-HERE.md](01-START-HERE.md) walked you through the eval *concepts* using the hand-rolled Python runner. This doc covers the same concepts as Inspect AI realizes them, so you can carry your mental model straight across.

Inspect AI is the framework you'll actually use in production. This primer takes ~30 minutes and ends with you running real evals locally.

---

## Chapter 0 — Why Inspect AI?

You learned the concepts (golden dataset, scorers, judges) with the hand-rolled Python runner. That was great for learning, but in production you want:

- A **web UI** to drill into individual sample failures.
- A **standard log format** so dashboards, CI, and humans all read the same data.
- **Built-in sandboxing** so the agent can run `mvn verify` without trusting it with your machine.
- **Vendor-neutral LLM access** so you can swap Anthropic ↔ OpenAI ↔ Bedrock without rewriting evals.

Inspect AI gives you all four. It's the UK AI Safety Institute's open-source eval framework, MIT-licensed, used by the world's serious AI evaluators.

**Java analogy.** The hand-rolled runner is to Inspect AI what calling `if (!actual.equals(expected)) throw` is to JUnit + AssertJ. They do the same thing; one has tooling and ecosystem around it.

---

## Chapter 1 — The five concepts that map across

| Hand-rolled runner | Inspect AI | What it is |
|---|---|---|
| `eval/golden/COMM-*/story.md` | **Sample** (`input`) | One unit of evaluation input |
| `eval/golden/COMM-*/expected_*` | **Sample** (`target`, `metadata`) | The reference answer + grading aids |
| Loop over goldens in `run_eval.py` | **Dataset** | A collection of Samples |
| The bit that runs the agent | **Solver** | The thing that produces an output to grade |
| `score_plan / code / review` functions | **Scorer** (`@scorer`) | The thing that grades the output |
| `print_scorecard` + JSON write | **Inspect View** + `.eval.json` | UI + standard log format |
| The whole script | **Task** (`@task`) | Dataset + Solver + Scorer bundled |

Everything you already understand maps directly. Inspect AI's contribution is **standardisation + tooling**.

---

## Chapter 2 — Install and hello world (15 minutes)

```bash
cd /Users/ganesh/Ideas/sdd-agent-framework
python3 -m venv .venv && source .venv/bin/activate
pip install -e ./inspect-evals
export ANTHROPIC_API_KEY=sk-ant-...   # or OPENAI_API_KEY if you prefer
inspect eval inspect-evals/tasks/hello_world.py --model anthropic/claude-opus-4-7
```

You should see a one-line green result in the terminal. Now:

```bash
inspect view
```

A browser tab opens with the run's per-sample drill-down. **This is the "aha" — every concept you learned in 01-START-HERE.md now has a UI.**

---

## Chapter 3 — Read one Task end-to-end

Open [inspect-evals/tasks/windsurf_plan_quality.py](../inspect-evals/tasks/windsurf_plan_quality.py). It is ~20 lines. The shape is always the same:

```python
@task
def windsurf_plan_quality() -> Task:
    return Task(
        dataset=load_capture_dataset(),          # the goldens (+ captures)
        solver=return_captured_output(),         # what to grade
        scorer=plan_quality(),                   # how to grade
    )
```

That's it. Memorize that shape. **Every Inspect AI Task is dataset + solver + scorer.**

The three stages of the plan differ only in the `solver=` line:

| Stage | Solver |
|---|---|
| A. Capture-and-grade | `return_captured_output()` — passes Sample's `metadata["captured_output"]` through as-is |
| B. Replay | `windsurf_full_replay_solver()` — chains planner prompt → generate → implementor prompt → generate |
| C. Agent | `sdd_agent_solver()` — Inspect AI's `basic_agent()` with `bash()` tool inside a Docker sandbox |

**Java analogy.** The Task is your `@SpringBootTest` class. The Dataset is your `@ParameterizedTest` argument source. The Solver is the method-under-test. The Scorer is the `assertThat` block.

---

## Chapter 4 — Read one Scorer end-to-end

Open [inspect-evals/scorers/plan_quality.py](../inspect-evals/scorers/plan_quality.py). Three things to notice:

1. **`@scorer(metrics=[accuracy(), mean(), stderr()])`** — decorator declares what aggregate stats Inspect AI computes across all Samples.
2. **`async def score(state: TaskState, target: Target) -> Score`** — the signature is fixed. `state.output.completion` is what the Solver produced. `state.metadata` carries everything else.
3. **Returns a `Score(value=..., answer=..., explanation=..., metadata=...)`** — `value` is 0.0–1.0 (Inspect AI convention). `metadata` shows up in the UI under that sample.

This file is a 1:1 port of `score_plan()` from the hand-rolled runner. **The scoring logic didn't change; only the wrapper did.** That's what "graduating to a framework" looks like.

---

## Chapter 5 — Stage A: run your first real eval (30 minutes)

Stage A is the capture-and-grade pattern. Use it because Windsurf is IDE-only — you can't headless-invoke it.

**Step 1.** Pick any JIRA ticket you've recently worked on (call it `COMM-201`). Run the `/plan` slash command in Windsurf as you normally would.

**Step 2.** Copy the resulting plan markdown into:
```
inspect-evals/dataset/captures/COMM-201/captured_spec.md
```

**Step 3.** Make sure `eval/golden/COMM-201/` exists with at least `story.md` and `rubric.json` (you may also have `expected_spec.md` and `expected_diff.patch`). If you don't have a golden for COMM-201 yet, use one of the existing demo ones (COMM-101/102/103) and put a capture under that name.

**Step 4.** Run:
```bash
inspect eval inspect-evals/tasks/windsurf_plan_quality.py --model anthropic/claude-opus-4-7
inspect view
```

**You will see**: a scorecard with one (or more) sample(s), each scored by `plan_quality`. Click into a sample to see the captured spec, the rubric, and exactly which keywords/files/ACs the scorer matched or missed.

**That's the entire feedback loop.** Iterate the `/plan` prompt in Windsurf → re-capture → re-run → compare. Same loop you'd use for any test suite.

---

## Chapter 6 — Stage B: stop relying on captures (a few days later)

Once you have 10–15 captures and you trust the scoring, graduate to Stage B. Now you re-run the Windsurf prompts *inside Inspect AI* instead of pasting in human captures.

**Step 1.** Find your real Windsurf `/plan` and `/implement` prompts. Copy them over the demo ones at `agent/scaffolding/planner.md` and `implementor.md`.

**Step 2.** Run:
```bash
inspect eval inspect-evals/tasks/windsurf_replay.py --model anthropic/claude-opus-4-7
inspect view
```

What just happened: the Solver chain in [inspect-evals/solvers/windsurf_replay.py](../inspect-evals/solvers/windsurf_replay.py) ran the planner prompt, fed its output into the implementor prompt, and produced a final diff — all without a human in the loop. All three scorers (plan / code / review) graded the result.

**Now you have a regression suite.** Every time anyone edits a slash-command prompt, run the same eval, diff against the committed baseline:

```bash
inspect eval inspect-evals/tasks/windsurf_replay.py \
    --model anthropic/claude-opus-4-7 \
    --log-dir ./logs
python3 inspect-evals/compare_to_baseline.py inspect-evals/logs inspect-evals/baselines/current.json
```

If any sample's score dropped, the script exits non-zero — perfect for CI.

---

## Chapter 7 — Stage C: agent-in-a-sandbox (when the agent is buildable)

When you wrap the Windsurf workflows in an autonomous agent, evaluating it requires sandboxing — you don't want the agent running `mvn`, `git`, `bash` on your laptop's filesystem.

Inspect AI ships Docker sandboxing. Your Task gets one extra line:
```python
sandbox=("docker", str(_SANDBOX_COMPOSE)),
```

And you can write scorers that exec inside the sandbox:
```python
@scorer(metrics=[accuracy()])
def mvn_verify(timeout=600):
    async def score(state, target):
        result = await sandbox().exec(["bash", "-lc", "mvn -f app/pom.xml verify"], timeout=timeout)
        return Score(value=1.0 if result.returncode == 0 else 0.0, ...)
    return score
```

See [inspect-evals/scorers/mvn_verify.py](../inspect-evals/scorers/mvn_verify.py) and [inspect-evals/tasks/sdd_agent_e2e.py](../inspect-evals/tasks/sdd_agent_e2e.py) for the complete pattern.

**The big payoff**: the same scorers you wrote for Stages A and B apply to Stage C unchanged. Only the Solver is different. That's the value of Inspect AI's separation of concerns.

---

## Chapter 8 — Inspect View, in 5 minutes

`inspect view` is the killer feature. Things to try:

- **Filter by score** — find every sample where `code_quality < 0.5`. Click in, read the scorer's `explanation` and `metadata` to see exactly what was missing.
- **Compare runs** — open two `.eval.json` files side-by-side to see which samples regressed.
- **Drill into LLM-judge prompts** — when you add a model-graded scorer (Chapter 9), Inspect View shows the full prompt sent to the judge and its raw response. Invaluable for debugging "why did the judge say 0.4?"
- **Share a link** — `inspect view --share` makes the local viewer accessible to a teammate over your network. Good for demos.

---

## Chapter 9 — Adding a model-graded scorer

So far you've only used deterministic scorers. To add an LLM-as-judge layer, Inspect AI gives you `model_graded_qa()` out of the box:

```python
from inspect_ai.scorer import model_graded_qa

# Inside your Task:
scorer=[
    plan_quality(),                          # deterministic
    code_quality(),                          # deterministic
    model_graded_qa(                         # LLM judge
        template="Given the JIRA story below, does the candidate spec capture the user's intent? Answer Y or N.\n\nStory: {question}\nSpec: {answer}",
        model="anthropic/claude-opus-4-7",
    ),
],
```

For more control, write a custom scorer that calls `get_model().generate()` and parses the result. The pattern is in the Inspect AI docs under "Model-Graded Scorers."

**Calibrate it.** Sample 10–20% of model-judge scores against human reviewers monthly. If the judge drifts (always too generous, or too harsh), tighten the prompt template.

---

## Chapter 10 — Where to go next

- **Inspect AI docs**: [inspect.aisi.org.uk](https://inspect.aisi.org.uk) — read "Solvers", "Scorers", "Sandboxing" in that order.
- **Inspect AI cookbook**: [github.com/UKGovernmentBEIS/inspect_evals](https://github.com/UKGovernmentBEIS/inspect_evals) — real-world Tasks you can crib from.
- **Multi-turn agent patterns**: search the Inspect docs for `basic_agent` and `solver chain`.
- **Your own**: take one real Commerce API PR from the last sprint, build it into `eval/golden/COMM-XXX/`, run Stage B against it, and tune your Windsurf prompts until you score above the baseline. That's the program in action.

---

## Cheat sheet

```bash
# Hello world (confirm install)
inspect eval inspect-evals/tasks/hello_world.py --model anthropic/claude-opus-4-7

# Stage A — grade captured Windsurf outputs
inspect eval inspect-evals/tasks/windsurf_plan_quality.py --model anthropic/claude-opus-4-7

# Stage B — fully automated replay (planner + implementor)
inspect eval inspect-evals/tasks/windsurf_replay.py --model anthropic/claude-opus-4-7

# Stage C — autonomous agent in Docker sandbox
inspect eval inspect-evals/tasks/sdd_agent_e2e.py --model anthropic/claude-opus-4-7 --sandbox docker

# Browse any run
inspect view

# Regression-diff a run vs baseline (use in CI)
python3 inspect-evals/compare_to_baseline.py inspect-evals/logs inspect-evals/baselines/current.json

# Promote a new baseline (after verifying the improvement is intentional)
python3 inspect-evals/compare_to_baseline.py inspect-evals/logs inspect-evals/baselines/current.json --promote

# Switch model providers
inspect eval ... --model openai/gpt-5
inspect eval ... --model bedrock/anthropic.claude-3-5-sonnet-20241022-v2:0
```

---

## ▶ Next: [03-MANUAL-TO-AGENT-CONSISTENCY.md](03-MANUAL-TO-AGENT-CONSISTENCY.md)

You can now run evals in Inspect AI. The final chapter answers the question that follows: **"How do I make sure manual Windsurf and the autonomous agent are graded by the same rules so I can compare them fairly?"** ~30 minutes, ends with a side-by-side comparison and a promotion checklist.
