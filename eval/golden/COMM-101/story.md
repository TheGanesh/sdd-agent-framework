# COMM-101: Order creation should reject 5G plan ordered with non-5G phone

**Type:** Bug
**Reporter:** Sales Ops
**Priority:** High

## Description
Today, a customer can place an order combining a plan that has `requires5g = true` with a phone where `supports5g = false`. The order is accepted by the API, but provisioning fails downstream and the customer never gets service. Sales Ops has flagged ~30 such orders in the past week.

## Acceptance Criteria
1. `POST /api/orders` returns HTTP 422 with code `INCOMPATIBLE_PHONE_PLAN` when the requested plan has `requires5g = true` and the requested phone has `supports5g = false`.
2. The order is NOT persisted in this case.
3. All existing valid combinations still succeed.
4. Unit test coverage for the new rejection path.

## Notes
- Business rule reference: BR-02 in `agent/context/domain-glossary.md` (currently documented as "not enforced").
- No schema changes required.
