# SDD Spec — COMM-101 (agent-produced)

## Story
- **JIRA ID:** COMM-101
- **Title:** Order creation should reject 5G plan ordered with non-5G phone
- **Type:** [x] Bug
- **Tier:** [x] Full SDD

## 1. Outcomes
- AC1: `POST /api/orders` returns 422 with code `INCOMPATIBLE_PHONE_PLAN` when plan requires 5G and phone does not support 5G.
- AC2: Order is not persisted in the rejection case.
- AC3: All currently valid combinations still succeed.
- AC4: New unit test covers the rejection path.

## 2. Scope Boundaries
- No DB changes. No new endpoints. No entity changes.

## 3. Constraints
- BR-02 from domain glossary.
- CPNI-02: error message references `planId`/`phoneId`, not customer fields.
- No new dependencies.

## 4. Prior Decisions
- Existing `BusinessRuleException` pattern, mapped to 422.

## 5. Task Breakdown
| # | File | Change | Reason |
|---|------|--------|--------|
| 1 | app/src/main/java/com/example/commerce/service/OrderService.java | Add 5G compatibility check after eligibility. | Enforce BR-02. |
| 2 | app/src/test/java/com/example/commerce/service/OrderServiceTest.java | Add `createOrder_rejects5gPlanWithNon5gPhone`. | Cover ACs. |

## 6. Verification Criteria
- `mvn -f app/pom.xml verify` passes.
- New test asserts 422 + INCOMPATIBLE_PHONE_PLAN + no save.
- Curl: Nokia G22 + Unlimited 5G → 422.
