# COMM-102: Add endpoint to cancel an order

**Type:** Feature
**Reporter:** Care Ops
**Priority:** Medium

## Description
Call center agents need a way to cancel an order that a customer regrets immediately after placing it. We need a single endpoint to flip the order from `CREATED` to `CANCELLED`. Once an order moves past `CREATED` (i.e. `CONFIRMED`), it can no longer be cancelled through this path — that requires a separate refund flow.

## Acceptance Criteria
1. New endpoint `POST /api/orders/{id}/cancel` flips an order in `CREATED` state to `CANCELLED` and returns the updated order (HTTP 200).
2. If the order is in `CONFIRMED` or `CANCELLED` state, the endpoint returns HTTP 422 with code `ORDER_NOT_CANCELLABLE`.
3. If the order does not exist, returns HTTP 404.
4. Unit test coverage for all three branches.
5. Web-layer test (`@WebMvcTest`) covering the success case.

## Notes
- Business rule reference: BR-03 in `agent/context/domain-glossary.md`.
- No schema changes (`Order.status` is already mutable).
