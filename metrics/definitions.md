# Metrics Definitions

Single source of truth for every metric the team reports on. Dashboards (Grafana / Splunk / Tableau) must compute exactly these formulas — no per-dashboard variants. If you need a new metric, add it here first.

Data sources are listed using `[SOURCE]` tags so the same metric can be reproduced from any of: JIRA, Bitbucket/GitHub Enterprise, Jenkins, SonarQube, the agent audit log.

---

## A. Eval-harness metrics (offline, per agent change)

### A1. Eval Score — Story
- **Definition:** weighted total returned by `eval/runners/run_eval.py` for a single golden story.
- **Formula:** `0.20 * plan_score + 0.50 * code_score + 0.30 * review_score`
- **Range:** 0–100.
- **Source:** `eval/baselines/scorecard-*.json`

### A2. Eval Score — Suite Average
- **Definition:** unweighted mean of A1 across all golden stories.
- **Use:** the headline "is the agent getting better" number.

### A3. Eval Regression Count
- **Definition:** number of stories whose A1 score dropped vs the promoted baseline.
- **Gate:** any value > 0 blocks promotion of a new prompt / model / scaffold.

---

## B. Production agent quality metrics (per AI-labelled PR)

A PR is "agent-labelled" iff it carries the `ai-generated` label set by the Implementor.

### B1. PR Acceptance Rate
- **Definition:** % of agent-labelled PRs merged without "significant rework".
- **Formula:** `merged_no_significant_rework / total_agent_prs_in_period`
- **"Significant rework" =** any of: > 30% of LOC in the merged commit was contributed by humans, OR ≥ 3 review iterations, OR PR was closed and reopened.
- **Source:** `[GITHUB/BITBUCKET]` PR API + `git blame` post-merge.
- **Target trajectory:** baseline → 60% within 6 months → 75% (top-quartile industry benchmark).

### B2. AI Code Retention (30d)
- **Definition:** % of LOC introduced by an agent-labelled PR that is still present in `main` 30 days after merge.
- **Formula:** `(ai_loc_at_merge - ai_loc_removed_within_30d) / ai_loc_at_merge`
- **Source:** `[GITHUB/BITBUCKET]` blame snapshot at merge + 30-day-later snapshot.
- **Target:** ≥ 0.85 (industry healthy band).

### B3. AI Code Share
- **Definition:** % of merged LOC in the period that originated from agent-labelled PRs.
- **Formula:** `loc_merged_from_ai_prs / total_loc_merged`
- **Source:** `[GITHUB/BITBUCKET]`
- **Sustainable band:** 25–40%. Above 40% correlates with rising rework rates in industry data.

### B4. Rework Hours per AI PR
- **Definition:** mean wall-clock hours from agent's first PR push to first human-approved commit on that PR.
- **Source:** `[GITHUB/BITBUCKET]` PR event timestamps.
- **Target trajectory:** trending down quarter over quarter.

### B5. Incidents per AI PR
- **Definition:** count of production incidents whose root cause links to an agent-labelled PR, divided by total agent-labelled PRs in the prior 90 days.
- **Source:** `[INCIDENT-MANAGEMENT-SYSTEM]` linked-PR field + `[GITHUB/BITBUCKET]` PR list.
- **Gate:** must not exceed the equivalent ratio for human-only PRs by > 25%. If it does, halt agent rollout pending review.

---

## C. Process metrics (DORA — keep as guardrails)

### C1. Lead Time for Change
- **Definition:** median hours from first commit on a feature branch to that change being deployed to production.
- **Source:** `[GITHUB/BITBUCKET]` first commit + `[JENKINS]` deploy event.

### C2. Deployment Frequency
- **Definition:** number of production deploys per day for Commerce API.
- **Source:** `[JENKINS]`

### C3. Change Failure Rate (CFR)
- **Definition:** % of deploys that result in a rollback or hotfix within 24 hours.
- **Source:** `[JENKINS]` + `[INCIDENT-MANAGEMENT-SYSTEM]`
- **Watch pattern:** "Acceleration Whiplash" — speed metrics improve while CFR rises. Treat any CFR rise > 2 percentage points alongside a B3 rise as a stop signal.

### C4. Mean Time to Recovery (MTTR)
- **Definition:** median hours from incident open to incident resolved.
- **Source:** `[INCIDENT-MANAGEMENT-SYSTEM]`

---

## D. Quality / static-analysis metrics

### D1. SonarQube Quality Gate Pass Rate (AI PRs)
- **Definition:** % of agent-labelled PR pipelines that pass SonarQube quality gate on first run.
- **Source:** `[SONARQUBE]` + `[JENKINS]`

### D2. New Critical/Blocker Issues per AI PR
- **Definition:** mean of (new Critical + Blocker SonarQube issues) introduced per agent-labelled PR.
- **Source:** `[SONARQUBE]`
- **Gate:** >0 new Blockers fails the PR; >2 new Criticals requires manual override.

### D3. Test Coverage Delta per AI PR
- **Definition:** post-merge JaCoCo line-coverage % minus pre-merge.
- **Source:** `[JENKINS]` JaCoCo report.
- **Gate:** must be ≥ 0.

---

## E. Developer experience (qualitative — quarterly)

### E1. Self-reported Time Saved per Developer per Week (hours)
- **Source:** quarterly survey.
- **Industry baseline:** ~3.6 hours/week.

### E2. Net Trust Score
- **Definition:** "On a 1–10 scale, how much do you trust the agent's PRs in your area of code?" — mean.
- **Source:** quarterly survey.
- **Watch:** trust trending down despite quality metrics being flat is a leading indicator of cultural rejection — investigate qualitatively.

### E3. Adoption Rate
- **Definition:** % of eligible JIRA tickets routed through the agent in the period.
- **"Eligible" =** ticket type ∈ {bug, feature, refactor, config} AND not flagged as P0/P1 incident response.
- **Source:** `[JIRA]`

---

## How metrics balance each other (don't game a single metric)

| If you push up... | Watch this for backsliding |
|---|---|
| B1 PR Acceptance Rate | C3 Change Failure Rate, B5 Incidents per AI PR |
| C2 Deployment Frequency | C3 Change Failure Rate, D2 New Critical Issues |
| B3 AI Code Share | B2 AI Code Retention, B4 Rework Hours |
| E3 Adoption Rate | E2 Net Trust Score |

A metrics review every two weeks should look at each row above as a pair, not in isolation.
