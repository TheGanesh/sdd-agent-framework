# SDD Agent Framework

A small, runnable example of an AI program for software teams — the kind where an AI reads a JIRA story and opens a pull request. You can run it, break it, and learn how every piece fits together using a tiny Spring Boot Commerce API as the example codebase.

## What is this for?

When a team starts using AI to write code, the hard question becomes:

> **"Is the AI getting better or worse over time?"**

The same way `JUnit` answers that question for your Java code, an **eval framework** answers it for an AI agent. This repo shows you what an eval framework looks like end-to-end — small enough to read in an afternoon, real enough to port into an enterprise (e.g. AT&T Commerce API) when you're ready.

---

## ▶ Your guided reading path

If you're new to AI evals, read these **in order**. Each is short, each is hands-on, and each ends pointing at the next.

| # | What to read | Time | What you'll learn |
|---|---|---|---|
| 0 | **You are here** (this README) | 2 min | What the repo is and how to navigate it |
| 1 | [docs/01-START-HERE.md](docs/01-START-HERE.md) | ~45 min | The eval concepts, with Java/JUnit analogies. Run the included Python script and see your first scorecard. |
| 2 | [docs/02-INSPECT-AI-PRIMER.md](docs/02-INSPECT-AI-PRIMER.md) | ~30 min | The same concepts using **Inspect AI** — the production-grade framework. Run real evals locally. |
| 3 | [docs/03-MANUAL-TO-AGENT-CONSISTENCY.md](docs/03-MANUAL-TO-AGENT-CONSISTENCY.md) | ~30 min | How to grade manual-Windsurf and the autonomous agent by the **same rules** so you can compare them fairly. |
| 4 | [governance/leadership-onepager.md](governance/leadership-onepager.md) | 5 min | The 1-page exec summary you'd show your manager at AT&T. |

**Total: ~2 hours**, easily broken into four 30-minute sessions. Start with #1 right now — everything else can wait.

---

## ⚡ Or, run it in 60 seconds (for the impatient)

```bash
python3 eval/runners/run_eval.py
```

You'll see three example AI outputs scored against three example JIRA stories — one perfect, one with a missing test, one with scope creep. That's the whole pattern in 60 seconds. Then go read [docs/01-START-HERE.md](docs/01-START-HERE.md) to understand what just happened.

---

## What's in this repo?

```
sdd-agent-framework/
├── README.md                ← you are here
├── docs/                    ← The guided reading path (start with 01)
│
├── app/                     A small Spring Boot REST API — the "codebase" the agent edits
├── sdd/                     Spec-Driven Development: spec template + tiering policy
├── agent/                   The AI agent prompts and the context they read
│
├── eval/                    Hand-rolled Python eval runner (for LEARNING the concepts)
│   ├── golden/              ← STATIC test cases (frozen "right answers")
│   ├── fixtures/            ← DYNAMIC in production — what the agent produced this run
│   │                          (pre-baked here so the demo runs without a real agent)
│   └── runners/             Compares fixtures vs golden → scorecard
├── inspect-evals/           Production-grade evals using Inspect AI (for REAL use)
│
├── metrics/                 What leadership sees on the dashboard
└── governance/              Audit log schema, CI gates, leadership one-pager
```

Every folder has either a README or files that explain themselves. The guided reading path above walks you through them in the right order.

---

## Glossary (skim now, refer back later)

| Term | One-line meaning |
|---|---|
| **SDD** (Spec-Driven Development) | Workflow: JIRA story → human-approved spec → code change → PR |
| **Agent** | The AI program that does the SDD workflow autonomously (Planner → Implementor → Verifier) |
| **Eval framework** | The "JUnit-for-AI" that grades whether the agent got better or worse |
| **Golden dataset** | A frozen set of past JIRA stories + their right answers — the test cases for the agent |
| **Scorer** | A function (or LLM) that grades the agent's output against the golden answer |
| **Rubric** | The per-story scoring rules — what specifically counts as "right" |
| **Inspect AI** | UK AI Safety Institute's open-source eval framework — the production path |
| **Windsurf** | The IDE where AT&T developers run the slash-command workflows today |

---

## Where to go after the reading path

Once you've read 01→02→03, these are the most useful references:

- **Want to make the framework work at AT&T?** → [governance/leadership-onepager.md](governance/leadership-onepager.md), then the [enterprise mapping section below](#appendix-mapping-the-skeleton-to-att-enterprise).
- **Want the metric definitions for the dashboard?** → [metrics/definitions.md](metrics/definitions.md).
- **Want to see the actual agent prompts?** → [agent/scaffolding/planner.md](agent/scaffolding/planner.md), [implementor.md](agent/scaffolding/implementor.md), [verifier.md](agent/scaffolding/verifier.md).
- **Want the compliance trail?** → [governance/audit-schema.md](governance/audit-schema.md) and [governance/ci-gates.yml](governance/ci-gates.yml).

---

<details>
<summary><b>Appendix A — The mental model (three loops)</b></summary>

This is the architecture the whole repo is built around. Don't worry about understanding it right now — chapters 01→03 unpack each loop. Bookmark and return.

```
Loop 1: ONE-TICKET LOOP — what happens for one JIRA story
─────────────────────────────────────────────────────────
JIRA story ──▶ Planner agent ──▶ Spec ──▶ (human approves) ──▶
Implementor agent ──▶ Branch + commits + PR ──▶ Jenkins/SonarQube ──▶
Verifier agent posts review ──▶ Human approves ──▶ Merge

Loop 2: AGENT-IMPROVEMENT LOOP — every time we change the agent
───────────────────────────────────────────────────────────────
Edit prompt / model / context ──▶ Run eval harness against golden set ──▶
Compare to baseline scorecard ──▶ Promote or reject the change

Loop 3: PROGRAM-HEALTH LOOP — what leadership watches
─────────────────────────────────────────────────────
Production AI metrics + DORA + SPACE ──▶ Biweekly metrics review ──▶
Tighten gates, expand scope, or pause rollout
```

Loop 1 is the work. Loop 2 protects loop 1 from regressions. Loop 3 protects the business from loops 1 and 2.

</details>

<details>
<summary><b>Appendix B — Mapping the skeleton to AT&T enterprise</b></summary>

The skeleton runs entirely on local files and a Python script — no infrastructure. Here's how each piece maps to the enterprise systems already in use:

| Skeleton artifact | Enterprise replacement |
|---|---|
| `eval/golden/COMM-XXX/story.md` | A real, closed JIRA story (pulled via JIRA API or MCP) |
| `eval/golden/COMM-XXX/expected_spec.md` | The human-curated spec (JIRA comment or Bitbucket doc) |
| `eval/golden/COMM-XXX/expected_diff.patch` | The merged PR diff (`git format-patch` from Bitbucket/GitHub Enterprise) |
| `eval/golden/COMM-XXX/rubric.json` | Same — committed to an internal `commerce-api-evals` repo |
| `eval/runners/run_eval.py` | Replaced by the Inspect AI runner — invoked from Jenkins on every agent change |
| `eval/judges/*.md` | Same — model-agnostic prompts |
| `agent/scaffolding/*.md` | Loaded as system prompts by the agent runtime that wraps your Windsurf workflows |
| `agent/context/*.md` | Same — refreshed periodically from the actual repo |
| `sdd/templates/spec.md` | Align headings with your Windsurf SDD workflow's output |
| `metrics/definitions.md` | Implemented in Grafana/Splunk/Tableau, formulas as written |
| `governance/audit-schema.md` | A Splunk/ELK index or relational table populated by the agent runtime |
| `governance/ci-gates.yml` | Add as a Jenkinsfile stage — same logic, Jenkins syntax |
| `app/` | The actual Commerce API microservice(s) |

**A 9-week porting plan** if you wanted to move this into AT&T tomorrow:
1. **Week 1–2**: stand up an internal `commerce-api-evals` repo and curate 5 real golden stories.
2. **Week 3–4**: port the Inspect AI runner to your CI; wire the LLM-judge to your approved LLM endpoint.
3. **Week 5–6**: add the agent prompts into the Windsurf/agent runtime; capture agent output into `eval/fixtures/`-style files.
4. **Week 7–8**: implement the audit log writes into Splunk/ELK; add the AI-PR Jenkinsfile stage.
5. **Week 9+**: build the metrics dashboard from `metrics/definitions.md`; start the biweekly review.

</details>

<details>
<summary><b>Appendix C — Design notes (what's intentional)</b></summary>

**Intentionally simple (so you can replace cleanly):**
- JSON rubrics, not YAML. Zero Python deps in the hand-rolled runner.
- LLM judge is stubbed in `eval/runners/run_eval.py` — production uses Inspect AI's real LLM-as-judge.
- Patch parsing is naïve substring matching — good enough for learning; production uses `unidiff` or Inspect AI's built-ins.
- No actual JIRA or Git integration — fixtures simulate agent output for the demo.
- `ci-gates.yml` is GitHub Actions syntax — port to Jenkinsfile in production.

**Deliberately strict (don't water down when you port):**
- **Three independent scoring dimensions** (plan / code / review) — never collapse to one number; single-score systems get gamed.
- **Deterministic checks first, LLM-judge second, human review on a 10–20% sample.** Cheap → expensive. Don't skip the deterministic layer.
- **Verifier is a separate agent**, ideally a different model family from the Implementor. The Implementor cannot grade itself.
- **`ai-generated` PR label is mandatory.** Without it, none of the production metrics work.
- **CPNI / PCI lints fail the build.** No exceptions, no overrides without security sign-off.

</details>
