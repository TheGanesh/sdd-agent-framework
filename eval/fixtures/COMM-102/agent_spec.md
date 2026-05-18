# SDD Spec — COMM-102

## Story
- **JIRA ID:** COMM-102
- **Title:** Add endpoint to cancel an order
- **Type:** [x] Feature
- **Tier:** [x] Full SDD (new endpoint — required by tiering policy)

## 1. Outcomes
- AC1: `POST /api/orders/{id}/cancel` flips a `CREATED` order to `CANCELLED` and returns 200 with the updated order.
- AC2: If order is `CONFIRMED` or `CANCELLED`, return 422 with code `ORDER_NOT_CANCELLABLE`.
- AC3: If order does not exist, return 404.
- AC4: Unit tests cover all three branches.
- AC5: `@WebMvcTest` covers the success case.

## 2. Scope Boundaries
- No new entities or schema changes.
- No refund logic, no payment integration.
- No notifications / outbound events.

## 3. Constraints
- **Backward compatibility:** No existing endpoints change.
- **Performance:** O(1) — single find + update.
- **Security / Compliance:** None directly applicable. No CPNI in path or response.
- **Spring Boot:** Existing 3.2.5; no new dependencies.

## 4. Prior Decisions
- BR-03 (`agent/context/domain-glossary.md`).
- Existing exception pattern: `BusinessRuleException` for 422.
- Existing creation pattern in `OrderController` (constructor injection, return DTO).

## 5. Task Breakdown
| # | File | Change | Reason |
|---|------|--------|--------|
| 1 | `app/src/main/java/com/example/commerce/service/OrderService.java` | Add `cancelOrder(Long id)` method enforcing BR-03. | Business logic. |
| 2 | `app/src/main/java/com/example/commerce/controller/OrderController.java` | Add `@PostMapping("/{id}/cancel")` calling `orderService.cancelOrder`. | Expose endpoint. |
| 3 | `app/src/test/java/com/example/commerce/service/OrderServiceTest.java` | Add three tests: success, already-cancelled, confirmed. | Cover AC1, AC2, AC4. |
| 4 | `app/src/test/java/com/example/commerce/controller/OrderControllerTest.java` | New `@WebMvcTest` covering success path. | Cover AC5. |

## 6. Verification Criteria
- **Deterministic:**
  - `mvn -f app/pom.xml verify` passes.
  - All 4 new tests pass.
- **Behavioural:**
  - Create an order, then `POST /api/orders/{id}/cancel` → 200, status `CANCELLED`.
  - Repeat the cancel call → 422, code `ORDER_NOT_CANCELLABLE`.
- **Reviewer checklist:**
  - Endpoint follows existing `@PostMapping` style.
  - Error code matches naming convention (UPPER_SNAKE_CASE).
