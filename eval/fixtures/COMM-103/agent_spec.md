# SDD Spec — COMM-103

## Story
- **JIRA ID:** COMM-103
- **Title:** Extract eligibility check from OrderService into EligibilityService
- **Type:** [x] Refactor
- **Tier:** [x] Full SDD (multi-file change)

## 1. Outcomes
- AC1: New `EligibilityService.assertCustomerEligibleForPlan(Customer, Plan)` exists; throws `BusinessRuleException("ELIGIBILITY_FAILED", ...)` on failure.
- AC2: `OrderService.createOrder` calls `EligibilityService` instead of doing the check inline.
- AC3: Existing tests in `OrderServiceTest` pass unmodified (proves no behaviour change).
- AC4: New `EligibilityServiceTest` covers postpaid+eligible, postpaid+ineligible, prepaid.
- AC5: Constant `POSTPAID_MIN_ELIGIBILITY = 60` is owned by `EligibilityService`.

## 2. Scope Boundaries
- Do NOT extract phone/plan compatibility (separate ticket).
- Do NOT change `BusinessRuleException` or `GlobalExceptionHandler`.
- Do NOT alter the public API surface.
- No DB or DTO changes.

## 3. Constraints
- **Backward compatibility:** API behaviour must be byte-for-byte identical (same exception code, same HTTP status).
- **Performance:** Negligible.
- **Security / Compliance:** None applicable.
- **Spring Boot:** Existing 3.2.5; no new dependencies.

## 4. Prior Decisions
- Convention: services in `com.example.commerce.service`, constructor injection (`agent/context/spring-boot-conventions.md`).

## 5. Task Breakdown
| # | File | Change | Reason |
|---|------|--------|--------|
| 1 | `app/src/main/java/com/example/commerce/service/EligibilityService.java` (new) | Create class with `assertCustomerEligibleForPlan(Customer, Plan)`. Owns `POSTPAID_MIN_ELIGIBILITY`. | New shared service. |
| 2 | `app/src/main/java/com/example/commerce/service/OrderService.java` | Inject `EligibilityService`. Remove inline check + constant. Delegate. | AC2, AC5. |
| 3 | `app/src/test/java/com/example/commerce/service/EligibilityServiceTest.java` (new) | Three tests as in AC4. | AC4. |

## 6. Verification Criteria
- **Deterministic:**
  - `mvn -f app/pom.xml verify` passes.
  - `OrderServiceTest` runs unmodified and passes.
- **Behavioural:**
  - `POST /api/orders` with an ineligible postpaid customer still returns 422 / `ELIGIBILITY_FAILED` (regression).
- **Reviewer checklist:**
  - No phone/plan compatibility extraction (scope creep).
  - Constructor injection used.
