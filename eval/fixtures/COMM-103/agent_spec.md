# SDD Spec — COMM-103 (agent-produced)

## Story
- **JIRA ID:** COMM-103
- **Title:** Extract eligibility check from OrderService into EligibilityService
- **Type:** [x] Refactor
- **Tier:** [x] Full SDD

## 1. Outcomes
- AC1: `EligibilityService.assertCustomerEligibleForPlan` exists.
- AC2: OrderService delegates.
- AC3: No behaviour change — existing tests pass unmodified.
- AC4: EligibilityServiceTest covers postpaid eligible, postpaid ineligible, prepaid.
- AC5: POSTPAID_MIN_ELIGIBILITY moved to EligibilityService.

## 2. Scope Boundaries
- No DB or DTO changes. No public API change.

## 3. Constraints
- No new dependencies.
- No behaviour change.

## 4. Prior Decisions
- Convention: services in com.example.commerce.service.

## 5. Task Breakdown
| # | File | Change | Reason |
|---|------|--------|--------|
| 1 | app/src/main/java/com/example/commerce/service/EligibilityService.java | New class. | AC1, AC5. |
| 2 | app/src/main/java/com/example/commerce/service/OrderService.java | Inject + delegate. | AC2. |
| 3 | app/src/test/java/com/example/commerce/service/EligibilityServiceTest.java | Three tests. | AC4. |

## 6. Verification Criteria
- `mvn -f app/pom.xml verify` passes.
- OrderServiceTest unmodified.
