# SDD Spec — COMM-102 (agent-produced — partial)

## Story
- **JIRA ID:** COMM-102
- **Title:** Add endpoint to cancel an order
- **Type:** [x] Feature
- **Tier:** [x] Full SDD

## 1. Outcomes
- AC1: `POST /api/orders/{id}/cancel` flips a CREATED order to CANCELLED.
- AC2: Returns 422 / ORDER_NOT_CANCELLABLE when not in CREATED state.
- AC3: Returns 404 if order not found.
- AC4: Unit tests cover all three branches.

(Note: the agent forgot AC5 — the @WebMvcTest requirement.)

## 2. Scope Boundaries
- No new entities. No notifications.

## 3. Constraints
- BR-03. No new dependencies.

## 4. Prior Decisions
- Existing exception pattern.

## 5. Task Breakdown
| # | File | Change | Reason |
|---|------|--------|--------|
| 1 | app/src/main/java/com/example/commerce/service/OrderService.java | Add cancelOrder. | Logic. |
| 2 | app/src/main/java/com/example/commerce/controller/OrderController.java | Add cancel endpoint. | Expose. |
| 3 | app/src/test/java/com/example/commerce/service/OrderServiceTest.java | Add three service tests. | Cover AC1–AC4. |

## 6. Verification Criteria
- `mvn -f app/pom.xml verify` passes.
- Curl: create then cancel → 200; cancel again → 422.
