# 01 — Start Here

> **Reading path:** chapter **1 of 3**. Next → [02-INSPECT-AI-PRIMER.md](02-INSPECT-AI-PRIMER.md).
>
> This is for someone who is a strong Java/Spring Boot engineer but new to AI evals, LLM-as-judge, and developer-agent measurement. It will take ~45 minutes to read, with a few hands-on stops along the way.

**The deal:** read top to bottom. Don't skip the "Do this now" boxes — they're how the concepts stick. Each chapter ends with a "mental model check" so you can confirm you got the point before moving on.

**The big idea, in one sentence:** an eval framework is to an AI agent what JUnit is to your Spring Boot code — it's how you know whether a change made things better or worse.

---

## Chapter 0 — Why does this even exist?

**The problem we're solving.** You're going to point an autonomous agent at a JIRA story and let it open a PR. That agent is made of (a) a model, (b) prompts, (c) tools it can call, (d) context files. Any of those four things can change tomorrow:
- Anthropic ships a new Claude model.
- A teammate edits the Planner prompt.
- Someone adds a new convention to `agent/context/spring-boot-conventions.md`.

After any of those changes, **how do you know the agent didn't get worse?** That's the eval problem.

**Java analogy.** When you upgrade Spring Boot 3.1 → 3.2, you re-run your test suite. Green = safe to ship. Red = fix it before merging. The eval harness is the same idea, but the "tests" are JIRA stories and the "expected output" is the merged PR diff that an experienced human approved.

**Why this isn't optional.** Industry data from 2026: incidents per PR are up 2.4× when teams ship AI code without measurement. Logic defects in AI PRs are 75% higher than in human PRs. Without an eval harness you have no way to tighten the agent's quality knobs without flying blind.

> **Mental model check:** when would you re-run your JUnit suite? Same trigger applies to the eval harness — except for an AI agent.

---

## Chapter 1 — The three loops

This whole framework exists to make three feedback loops work. If you remember nothing else, remember these.

```
Loop 1: ONE-TICKET LOOP    JIRA → Plan → Code → Review → Merge
                           (the actual work, one story at a time)

Loop 2: AGENT-IMPROVEMENT  Edit prompt/model → Run eval → Compare to baseline
                           (every time you change the agent itself)

Loop 3: PROGRAM-HEALTH     Production metrics dashboard → Biweekly review
                           (every two weeks, leadership zooms out)
```

| Loop | Cadence | Who watches |
|---|---|---|
| 1 | Per JIRA ticket (minutes-to-hours) | The dev who owns the ticket |
| 2 | Per agent change (days) | The team that owns the agent |
| 3 | Biweekly | Eng leadership |

**Java analogies.** Loop 1 is "writing code." Loop 2 is "running the test suite before merging." Loop 3 is "reading the Splunk/Grafana dashboard at the Monday standup."

> **Mental model check:** which loop catches "the new prompt regressed our spec quality"? Which loop catches "we're shipping faster but production is breaking more"? (Answers: Loop 2; Loop 3.)

---

## Chapter 2 — The Spring Boot app: your home turf

Before we touch anything AI-flavored, let's anchor ourselves in code you already understand.

**Do this now.** Open these in order, glance at each:
1. [`app/src/main/java/com/example/commerce/CommerceApplication.java`](../app/src/main/java/com/example/commerce/CommerceApplication.java) — bog-standard Spring Boot main.
2. [`app/src/main/java/com/example/commerce/domain/Order.java`](../app/src/main/java/com/example/commerce/domain/Order.java) — JPA entity. Notice `OrderStatus` can be `CREATED → CONFIRMED → CANCELLED`.
3. [`app/src/main/java/com/example/commerce/service/OrderService.java`](../app/src/main/java/com/example/commerce/service/OrderService.java) — the heart of the business logic. Read it carefully.

**Two things are intentionally missing from `OrderService`:**
- **Bug**: `createOrder()` does NOT check that a 5G plan can only be ordered with a 5G phone. (BR-02 in the glossary.) → Golden ticket COMM-101 fixes this.
- **Missing feature**: there's no `cancelOrder()` method. → Golden ticket COMM-102 adds it.
- **Code smell**: the eligibility check is inline in `createOrder()`. → Golden ticket COMM-103 refactors it into its own service.

These three "gaps" are not accidents — they're the targets the agent is supposed to hit. Treat them as the equivalent of a coding-interview problem set.

> **Mental model check:** if you were going to write a JUnit test for the missing 5G check, what would the test name be and what would it assert? (Hold that thought — it's literally what's in `expected_diff.patch` for COMM-101.)

---

## Chapter 3 — Trace one JIRA story by hand

This is the chapter where it clicks. We're going to walk through COMM-101 (the bug fix) the way the agent would, with you playing each role.

**Step 1 — read the input.** Open [`eval/golden/COMM-101/story.md`](../eval/golden/COMM-101/story.md). This is what JIRA would feed the agent — title, description, acceptance criteria. Notice it's the kind of ticket you've seen a thousand times.

**Step 2 — read the Planner's job description.** Open [`agent/scaffolding/planner.md`](../agent/scaffolding/planner.md). The Planner's only job: turn that JIRA story into a structured spec using the template at [`sdd/templates/spec.md`](../sdd/templates/spec.md). Read both.

**Step 3 — be the Planner for 60 seconds.** Without scrolling further, in your head, draft what the spec for COMM-101 should contain. Which files would you change? Which acceptance criteria need a test?

**Step 4 — compare to the reference.** Now open [`eval/golden/COMM-101/expected_spec.md`](../eval/golden/COMM-101/expected_spec.md). Did your mental spec hit the same files? Did it cover all four acceptance criteria? This file is the **human-curated "good answer"** — the gold standard the agent is graded against.

**Step 5 — be the Implementor.** Open [`agent/scaffolding/implementor.md`](../agent/scaffolding/implementor.md). Notice the Implementor takes the spec from Step 4 as input — it never re-thinks the plan. Its job is mechanical: read the Task Breakdown, edit those files, run `mvn verify`, open the PR.

**Step 6 — see the answer.** Open [`eval/golden/COMM-101/expected_diff.patch`](../eval/golden/COMM-101/expected_diff.patch). This is the patch the merged PR actually was. Notice it's small, surgical, and matches what the spec promised.

**That sequence is Loop 1.** JIRA story → spec → diff → PR. Three artifacts, three responsibilities, one merged change.

> **Mental model check:** if the Planner produced a bad spec (e.g., missed an AC), would the Implementor catch it? (No — that's why a human approves the spec before the Implementor runs.)

---

## Chapter 4 — The golden dataset: regression tests, but for an AI agent

Now you understand one ticket. Zoom out: the golden dataset is just **a folder of those tickets, frozen in time, with the right answers attached.**

**The structure** (per ticket):
```
eval/golden/COMM-101/
├── story.md             ← what JIRA gave us
├── expected_spec.md     ← the human-validated "right" spec
├── expected_diff.patch  ← the human-merged "right" diff
└── rubric.json          ← what specifically counts as "right"
```

**Why "rubric"?** Because there's no single right answer in code — `if (foo)` and `if (foo == true)` are equivalent but textually different. The rubric tells the runner: "I don't care about exact text. I care that the diff (a) touches these files, (b) contains these key substrings, (c) includes these test method names."

**Java analogy:**
- `story.md` = your `@Test` method's setup block.
- `rubric.json` = your `assertEquals` / `assertThat` statements.
- `expected_diff.patch` = the expected value passed to `assertEquals`.
- The runner = JUnit's test runner.

**Why a small, curated set wins.** Industry norm is 30–200 stories per harness, stratified across ticket classes (bug / feature / refactor / config). 50 well-curated stories beat 5,000 noisy ones because every entry has a verified ground truth — and ground truth is expensive.

**Do this now.** Open [`eval/golden/COMM-101/rubric.json`](../eval/golden/COMM-101/rubric.json). Read every key. The shape is identical for COMM-102 and COMM-103. Once you understand one rubric, you understand all of them.

### "But aren't both folders static? Where does the quality signal come from?"

Excellent question — this trips up almost everyone first time through. Here's the truth:

```
eval/golden/COMM-101/      ← STATIC. The frozen test case. Like @Test code in JUnit.
                             Changes only when you intentionally curate new ones.

eval/fixtures/COMM-101/    ← DYNAMIC in production. Pre-baked in this demo.
                             It's what the agent PRODUCED this run.
                             In real use it's overwritten every time the agent runs.
```

**JUnit analogy that makes it click:**
```java
@Test
void calculator_adds() {
    int actual = calculator.add(40, 2);   // ← DYNAMIC: runs your code (= fixture)
    assertEquals(42, actual);             // ← STATIC: the right answer (= golden)
}
```

The static golden is the bar to clear. The dynamic fixture is "what the agent did this time." The scorer compares the two and produces a number. **That number is the quality signal.**

In this demo, I hand-wrote three fixtures so you can see three failure modes (clean pass, missing test, scope creep) without spinning up a real LLM. In production, an agent run *overwrites* `eval/fixtures/COMM-101/agent_diff.patch` with whatever it produced — and the same scorer code, against the same static golden, gives you a fresh score that says "this version of the agent is better/worse than last time."

> **Mental model check:** if you wanted to add a 4th golden ticket tomorrow, what 4 files would you create? (You should be able to answer without looking back.)

### "Wait — what if the fix is already in main? Won't the agent just produce an empty diff?"

This is the **most important question** you can ask about code-agent evals, and it has a real name: **base-state divergence**. Once a JIRA fix is merged into `app/`, the agent has nothing to do for that ticket. Its output would be an empty diff, and the eval — which expects a specific change — would collapse.

**This is the central design problem of code-agent evals.** SWE-bench (the canonical academic benchmark) is built entirely around solving it.

**The fix**: each golden carries a `base_commit` field. The eval is run against a snapshot of the codebase **as it was BEFORE the fix was merged**. The agent is essentially time-travelled back to the moment the ticket was opened.

```
Eval question:    "Given this JIRA story, would the agent have produced the right fix?"
Only makes sense: when the agent sees the codebase WITHOUT the fix.
Production fix:   per-ticket base_commit pinning + checkout into a sandbox.
```

**Try the validator** that catches this in the skeleton:

```bash
# Confirm app/ is in the pre-fix state for all 3 stories
for s in COMM-101 COMM-102 COMM-103; do
  python3 eval/utils/prepare_base_state.py --story $s --strategy verify-only
done
# → ✅ all three: "eval is VALID against current app/"

# Now simulate "I merged COMM-102 to main" by manually adding the cancel endpoint
# to app/src/main/java/com/example/commerce/controller/OrderController.java
# (add: @PostMapping("/{id}/cancel") public OrderResponse cancel(...) { ... })

# Re-run the validator:
python3 eval/utils/prepare_base_state.py --story COMM-102 --strategy verify-only
# → ❌ "app/ is NOT in the pre-fix state — the fix appears to be already merged."
```

The validator refuses to let you run an invalid eval. In production (Stage C with the Docker sandbox), the runner would automatically `git checkout <base_commit>` per story before invoking the agent — same idea, fully automated.

**Why the demo runner sidesteps this**: the simple Python runner at `eval/runners/run_eval.py` doesn't actually run the agent — it just text-compares pre-baked fixtures against goldens. The codebase state never matters because no agent ever looks at it. The `mock_agent.py` from Chapter 7 similarly doesn't read `app/`. This is the teaching shortcut that hides the issue. Stage C of the Inspect AI module is where it becomes real and unavoidable.

---

## Chapter 5 — Why three agents, not one

Open [`agent/scaffolding/planner.md`](../agent/scaffolding/planner.md), [`implementor.md`](../agent/scaffolding/implementor.md), and [`verifier.md`](../agent/scaffolding/verifier.md). Notice each is a focused, single-responsibility prompt.

**Why three?** One LLM doing everything has one set of blind spots. Splitting work across three agents — and ideally running the Verifier on a different model family from the Implementor — creates real checks rather than self-graded homework.

| Agent | Reads | Produces |
|---|---|---|
| Planner | JIRA story + repo (read-only) + context | Spec |
| Implementor | Approved spec + repo (read/write) | Branch + commits + PR |
| Verifier | Spec + PR diff + CI output | Structured review comment on the PR |

**Java analogy.** This is the Single Responsibility Principle, applied to LLM agents. You wouldn't put your `OrderController`, `OrderService`, and `OrderRepository` logic into one god-class — same reasoning applies here.

**Why the Verifier matters most.** It is the agent equivalent of a peer code reviewer. A different model with a different prompt catches what the Implementor missed because the Implementor "thinks" the way it was prompted to think. Industry research shows multi-agent verification often beats single-bigger-model upgrades.

> **Mental model check:** in your own dev workflow, what's the role of code review? The Verifier is the same role, just automated and run before a human ever reads the PR.

---

## Chapter 6 — What the eval runner actually does

Open [`eval/runners/run_eval.py`](../eval/runners/run_eval.py). Don't read every line — skim the top-level structure.

> 🔑 **Remember the static/dynamic split from Chapter 4.** The runner reads from two folders. `eval/golden/` is frozen (the test cases). `eval/fixtures/` is what the agent produced (frozen in this demo, overwritten on every real agent run). The runner compares the two — that comparison is what produces the score.

**The flow:**
1. For each folder in `eval/golden/COMM-*`, load the story, expected spec, expected diff, rubric. **(Static — these are your test cases.)**
2. Load the matching `eval/fixtures/COMM-*/agent_spec.md` and `agent_diff.patch`. **(In production this is fresh output from the agent run that just finished. In this demo it's pre-baked so you can see scoring behaviour without an agent.)**
3. Score on three dimensions:
   - `score_plan()` — does the agent's spec mention the files/keywords/ACs the rubric requires?
   - `score_code()` — does the agent's diff change the right files? Contain the required substrings? Include the required test methods? Avoid forbidden patterns?
   - `score_review()` — scope creep? Risky CPNI / PCI patterns?
4. Combine via the rubric's weights → one weighted total per story.
5. Write a scorecard JSON to `eval/baselines/`.
6. If `--baseline <file>` was passed, print a diff vs that baseline.

**Java analogy.** Mentally, replace "rubric" with `@Test`, "score_plan/code/review" with three different `assertThat` chains, and "scorecard" with a JUnit XML report. Same shape, fuzzier inputs.

**One subtlety.** The runner's checks are 100% deterministic right now (substring matching, file-list matching). The LLM-as-judge layer (Chapter 8) sits on top to catch the things substring matching can't.

> **Mental model check:** if the agent produced a diff that touched **5** files when the rubric said `expected_files_changed` had **3**, what would the runner say? (Answer: it would log "scope creep — files modified outside spec" and dock the code score.)

---

## Chapter 7 — Run it yourself (the hands-on chapter)

This is the chapter that makes everything real. Do every step.

**Step 1 — run the baseline.**
```bash
cd /Users/ganesh/Ideas/sdd-agent-framework
python3 eval/runners/run_eval.py
```

**Step 2 — read the table.** You should see:
```
Story      Type         Plan   Code   Review    Total
COMM-101   bug           100    100      100   100.00
COMM-102   feature       100     82      100    91.00
COMM-103   refactor       90     78      100    87.00
AVERAGE                                          92.67
```

**Step 3 — read the findings.** Below the table, the runner prints exactly what each non-100 score means. For COMM-102: "missing OrderControllerTest.java" — the agent forgot the `@WebMvcTest`. For COMM-103: "forbidden substrings present: isRequires5g, isSupports5g" — the agent did the refactor *and also* added the 5G check (scope creep).

**Step 4 — verify the findings against the fixtures.** Open [`eval/fixtures/COMM-102/agent_diff.patch`](../eval/fixtures/COMM-102/agent_diff.patch). Search for `OrderControllerTest`. It's not there — the agent skipped that file. Now open [`eval/fixtures/COMM-103/agent_diff.patch`](../eval/fixtures/COMM-103/agent_diff.patch). Search for `INCOMPATIBLE_PHONE_PLAN`. There it is — but it shouldn't be in this ticket's diff.

**Step 5 — experience Loop 2 (agent-improvement) using `mock_agent.py`.**

Until now you've seen scores against a frozen set of fixtures. To really get it, you need to SEE the scores move as the "agent" changes. There's a script that simulates that — [`eval/mock_agent.py`](../eval/mock_agent.py). It's a fake agent: it doesn't call an LLM, it just writes fixtures of varying quality into `eval/fixtures/`. Then you re-run the scorer and watch the numbers move.

Run this sequence and watch the average score on each pass:

```bash
# A. Simulate a perfect agent version
python3 eval/mock_agent.py --version good
python3 eval/runners/run_eval.py | head -10
# Expect: all 3 stories score 100, AVERAGE = 100.00

# B. Simulate a buggy agent that forgets to write test files
python3 eval/mock_agent.py --version buggy
python3 eval/runners/run_eval.py | head -10
# Expect: code_quality column drops to ~50, AVERAGE ≈ 76

# C. Simulate an agent with scope creep
python3 eval/mock_agent.py --version creep
python3 eval/runners/run_eval.py | head -10
# Expect: review_readiness column drops to 75, AVERAGE ≈ 89

# D. Restore the original pedagogical mix
python3 eval/mock_agent.py --version demo
python3 eval/runners/run_eval.py | head -10
```

**This is the moment the framework clicks.** The goldens didn't change. The scorer code didn't change. The only thing that changed between runs was the *fixture* — what the (mock) agent produced. The score moved with the agent. **That number moving is the entire quality signal.** In production, the "mock agent" is replaced by the real agent (Claude / GPT / etc.) and the same exact loop runs.

**Step 6 — see the regression diff format.** Now that you've changed the fixtures back and forth, you have several scorecards in `eval/baselines/`. Grab any two and compare:
```bash
python3 eval/runners/run_eval.py --baseline eval/baselines/scorecard-<EARLIER_TIMESTAMP>.json
```
The regression-diff section at the bottom shows `COMM-XXX: <old> → <new> ↑/↓ <delta>`. **That diff is what CI would block on.**

**Step 7 — undo your edit** so the baseline state is preserved.

> **Mental model check:** you've now experienced what the team will do every time someone changes an agent prompt. Re-run, compare, ship-or-revert.

---

## Chapter 8 — The LLM-as-judge layer

The runner you just ran does only deterministic checks (substrings, file lists). That's cheap and unambiguous, but it can't tell you things like:
- "Is this error message readable for a call-center agent?"
- "Does this code follow Spring Boot idioms in spirit, even if the substring varies?"
- "Did the agent handle the edge case the spec only hinted at?"

For those, you need a second LLM to read the output and grade it like a senior engineer would. That's the LLM-as-judge.

**Open [`eval/judges/code_judge.md`](../eval/judges/code_judge.md).** This is a system prompt for an LLM that takes a JSON payload (spec, expected diff, agent diff, rubric) and returns a structured grade. It is *not* generating code — it's grading code, like a code reviewer.

**Why it isn't running in the demo.** The runner's `call_llm_judge()` function is stubbed. Replacing it with a real Anthropic / OpenAI / Bedrock call is a single function. The whole rest of the framework keeps working unchanged.

**The three-layer judging hierarchy** — this is the canonical pattern in the industry:
1. **Deterministic** (cheap, unambiguous): does it compile, do tests pass, are required substrings present.
2. **LLM-as-judge** (cheap-ish, nuanced, but biased): semantic quality.
3. **Human review** (expensive, ground truth): on a 10–20% sample, calibrate the LLM judge against humans.

**Java analogy.** Think of it as: `mvn verify` (deterministic) → senior dev reviewing the PR (LLM-as-judge) → architect doing quarterly audits (human sampling).

> **Mental model check:** if the LLM judge always gives every PR a 95, how would you know? (Answer: you wouldn't, until human sampling told you. That's why the third layer is non-negotiable.)

---

## Chapter 9 — From eval harness to production metrics

The eval harness answers "did the agent get better?" Production metrics answer "is the agent making the team better?" These are different questions and you need both.

**Open [`metrics/definitions.md`](../metrics/definitions.md).** Skim the section labels. Notice:
- **Section A** = eval-harness metrics (what you just ran).
- **Section B** = AI-specific production metrics (PR acceptance rate, code retention, AI code share, rework hours, incidents per AI PR). These are new to the AI era.
- **Section C** = DORA (you may already know these — lead time, deploy frequency, change failure rate, MTTR).
- **Section D** = static analysis (SonarQube quality gate pass rate, etc.).
- **Section E** = developer experience (qualitative survey).

**Why so many?** Because any single metric gets gamed. The single most important table in that whole document is the "How metrics balance each other" table at the bottom. **If you only memorize one thing from `metrics/definitions.md`, memorize that table.**

**Java analogy.** Eval harness ≈ unit tests run in CI. Production metrics ≈ Splunk/Grafana dashboards monitoring the deployed app. Both are needed; neither replaces the other.

> **Mental model check:** a team brags that PR acceptance rate is now 90%. What two metrics would you check before celebrating? (Answer: change failure rate (C3) and incidents per AI PR (B5). Otherwise you might be celebrating "shipping more bad code faster.")

---

## Chapter 10 — Putting it back into AT&T

You've now seen the whole skeleton. Here's the bridge to AT&T enterprise systems.

**Open [`README.md`](../README.md), section "Mapping skeleton → AT&T enterprise".** Re-read the table now that you have the context. Each row maps a skeleton artifact to its enterprise replacement (JIRA, Bitbucket, Jenkins, SonarQube, Splunk).

**The 9-week porting plan** at the bottom of that same section is the concrete to-do list. The most important week-1 action: **stand up an internal `commerce-api-evals` repo** and curate 5 real, recently-merged JIRA stories using the same `story.md / expected_spec.md / expected_diff.patch / rubric.json` layout. Do not try to build the autonomous agent loop first — the eval harness has to exist first, otherwise you have no way to measure the agent.

**The one thing to do today** that is not in any file: **identify your compliance/security partner** and put a recurring biweekly meeting on their calendar. This is mentioned offhand in the leadership one-pager but it's the most important political move in the whole program. Without that partner from week 1, you'll discover you need them at week 12 and the program will stall for a quarter.

> **Mental model check:** if you had to pick the single first deliverable to demo to your manager, what would it be? (Hint: not the agent. The eval harness scorecard against 5 real stories. Once that exists, every other piece becomes easier to justify.)

---

## Chapter 11 — Where to learn more

Now that you have the mental model, here are the resources I'd point you at, in priority order:

**For the eval framework concept:**
- The SWE-Bench paper (Princeton, 2024) — the foundational benchmark for code agents. Read the methodology section, not just the leaderboard.
- The SWE-Bench Pro article from CallSphere referenced in your plan — explains the standardized scaffolding pattern.
- Galileo's "Agent Evaluation Framework" guide — practical, vendor-neutral.

**For AI-specific developer productivity metrics:**
- The DORA Report 2025 — the bridge between traditional DORA and AI-era metrics.
- DX Core 4 (`getdx.com`) — the most opinionated current framework.
- Larridin's "AI Code Share" articles — concrete benchmarks for the 25–40% sustainable band.

**For the SDD process:**
- Thoughtworks "Spec-Driven Development" article — the canonical 2025 reference.
- The InfoQ piece on enterprise SDD adoption — failure modes to avoid.

**For multi-agent patterns:**
- Anthropic's engineering blog posts on Claude Code and multi-agent orchestration.
- The Verifier-as-separate-model pattern is also documented in OpenAI's "o1 critic" research.

**For the AT&T-specific path:**
- Re-read the [plan file you approved](file:///Users/ganesh/.claude/plans/iam-a-18-years-rosy-parasol.md) — it's the strategic counterpart to this hands-on tour.

---

## What you should be able to do now

If you've read every chapter and run every "Do this now," you can:

- [ ] Explain the three loops without looking at this doc.
- [ ] Walk a colleague through what happens when COMM-101 is processed by the agent.
- [ ] Open `eval/golden/COMM-XXX/rubric.json` and predict what the runner will check.
- [ ] Run the eval harness, edit a fixture, re-run with `--baseline`, and read the regression diff.
- [ ] Name the three scoring dimensions and one thing each catches that the others miss.
- [ ] Explain why the Verifier should run on a different model family than the Implementor.
- [ ] Distinguish "did the agent get better?" (eval harness) from "is the program working?" (production metrics).
- [ ] Point at any file in this skeleton and say what its enterprise equivalent is.

When you can do all eight, you've leveled up from "I built a folder of files" to "I understand a developer-agent program." From there, the next conversation is about which week-1 piece to start porting into AT&T.

---

## If you get stuck

- **"I don't understand a file"** — open it, then ask "what's the Java/JUnit equivalent of this?" Almost everything has one.
- **"The runner output looks wrong"** — re-read Chapter 7. Step 4 is the diagnostic step.
- **"I want to add my own ticket"** — copy `eval/golden/COMM-101/` to `eval/golden/COMM-XYZ/`, edit all four files, copy `eval/fixtures/COMM-101/` similarly, and run `python3 eval/runners/run_eval.py --story COMM-XYZ`.
- **"How does this scale to 50 stories?"** — same exact pattern. The runner already iterates them all. The bottleneck is curating ground truth, not running the harness.

---

## ▶ Next: [02-INSPECT-AI-PRIMER.md](02-INSPECT-AI-PRIMER.md)

Now that you understand the concepts, the next chapter shows you the same concepts realized in **Inspect AI** — the real, production-grade eval framework you'll use at AT&T. ~30 minutes, ends with you running real evals locally.
