# SDD Spec — COMM-101

## Story
- **JIRA ID:** COMM-101
- **Title:** Order creation should reject 5G plan ordered with non-5G phone
- **Type:** [x] Bug
- **Tier:** [x] Full SDD (touches business rule, public API behaviour)

## 1. Outcomes
- AC1: `POST /api/orders` returns 422 with code `INCOMPATIBLE_PHONE_PLAN` when `plan.requires5g && !phone.supports5g`.
- AC2: Order is not persisted in the rejection case.
- AC3: All existing valid combinations still succeed (existing tests stay green).
- AC4: New unit test covers the rejection path.

## 2. Scope Boundaries
- No DB schema changes.
- No new endpoints.
- No changes to `Phone`, `Plan`, or `Customer` entities.
- No changes to other services.

## 3. Constraints
- **Backward compatibility:** All currently-valid orders must continue to succeed.
- **Performance:** Negligible — a single boolean check.
- **Security / Compliance:** None applicable. No CPNI/PCI fields in error message (CPNI-02 — error message references `planId` and `phoneId` only).
- **Spring Boot:** Stay on existing 3.2.5; no new dependencies.

## 4. Prior Decisions
- Business rule BR-02 (`agent/context/domain-glossary.md`) — already documented, just not enforced.
- Existing exception pattern: throw `BusinessRuleException(code, message)`; mapped to 422 by `GlobalExceptionHandler`.

## 5. Task Breakdown
| # | File | Change | Reason |
|---|------|--------|--------|
| 1 | `app/src/main/java/com/example/commerce/service/OrderService.java` | After eligibility check, add: if `plan.isRequires5g() && !phone.isSupports5g()` then throw `BusinessRuleException("INCOMPATIBLE_PHONE_PLAN", ...)`. | Enforce BR-02. |
| 2 | `app/src/test/java/com/example/commerce/service/OrderServiceTest.java` | Add test `createOrder_rejects5gPlanWithNon5gPhone`. | Cover AC1–AC4. |

## 6. Verification Criteria
- **Deterministic:**
  - `mvn -f app/pom.xml verify` passes.
  - New test fails on the unpatched code, passes after.
  - No SonarQube quality-gate regression.
- **Behavioural:**
  - `curl -X POST /api/orders -d '{"customerId":1,"phoneId":3,"planId":1}'` (Nokia G22 + Unlimited 5G) → 422, `code=INCOMPATIBLE_PHONE_PLAN`.
  - `curl -X POST /api/orders -d '{"customerId":1,"phoneId":1,"planId":1}'` (iPhone 15 Pro + Unlimited 5G) → 201.
- **Reviewer checklist:**
  - Order of checks is sensible: existence → eligibility → compatibility.
  - Error message is human-readable for call-center channel.
