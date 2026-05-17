# COMM-103: Extract eligibility check from OrderService into EligibilityService

**Type:** Refactor
**Reporter:** Architecture
**Priority:** Low

## Description
The eligibility check (postpaid plan + min eligibility score) currently lives inline in `OrderService.createOrder`. We have other upcoming features (line addition, plan upgrade) that need the same rule. Extract the check into a dedicated `EligibilityService` so it can be reused without duplication.

## Acceptance Criteria
1. New class `EligibilityService` in package `com.example.commerce.service` with method `assertCustomerEligibleForPlan(Customer, Plan)` that throws `BusinessRuleException("ELIGIBILITY_FAILED", ...)` on failure.
2. `OrderService.createOrder` delegates the eligibility check to `EligibilityService` instead of doing it inline.
3. Behaviour is unchanged: every existing test in `OrderServiceTest` still passes without modification.
4. New unit test class `EligibilityServiceTest` with at least three cases: postpaid + eligible, postpaid + ineligible, prepaid (always allowed).
5. The constant `POSTPAID_MIN_ELIGIBILITY = 60` moves from `OrderService` to `EligibilityService`.

## Notes
- Pure refactor — no behaviour change visible to API clients.
- Watch for scope creep: do NOT also extract phone/plan compatibility (that's a separate ticket).
