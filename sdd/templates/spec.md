# SDD Spec Template

> Use this template for every JIRA story routed through the agent. The Planner produces this; a human approves before the Implementor runs. Keep each section tight — one screen total is the goal. Long specs no one reads are the #1 SDD failure mode ("spec theater").

---

## Story
- **JIRA ID:** `<COMM-XXX>`
- **Title:** <one-line summary>
- **Type:** [ ] Bug  [ ] Feature  [ ] Refactor  [ ] Config/Upgrade
- **Tier:** [ ] Lightweight (≤ 1 file, ≤ 50 LOC)  [ ] Full SDD (everything else)

## 1. Outcomes
What does success look like, in the language of the JIRA acceptance criteria?
- AC1: ...
- AC2: ...
- AC3: ...

## 2. Scope Boundaries
What is explicitly NOT in scope for this change?
- ...
- ...

## 3. Constraints
Hard constraints that must hold:
- **Backward compatibility:** ...
- **Performance:** ...
- **Security / Compliance:** ... (CPNI / PCI rules — see `agent/context/compliance-rules.md`)
- **Spring Boot version / framework:** ...
- **Other:** ...

## 4. Prior Decisions
Links to ADRs, related PRs, related JIRA epics that the implementation must respect:
- ...
- ...

## 5. Task Breakdown
Concrete, file-level changes. Each item should be small enough that a reader can predict the diff.

| # | File | Change | Reason |
|---|------|--------|--------|
| 1 | `app/src/main/java/.../X.java` | <add method / edit logic / delete> | <why> |
| 2 | `app/src/test/java/.../XTest.java` | <add tests for ...> | <why> |

## 6. Verification Criteria
How will the agent and a human know this is done?
- **Deterministic:**
  - `mvn -f app/pom.xml verify` passes
  - New tests cover AC1, AC2, AC3
  - No SonarQube quality-gate regression
- **Behavioural:**
  - <curl example or test scenario>
- **Reviewer checklist:**
  - <domain-specific things a senior reviewer would look for>
