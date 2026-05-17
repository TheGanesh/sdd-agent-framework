# Domain Glossary (Commerce API)

The Planner and Implementor must use these terms exactly. The Verifier flags inconsistent terminology.

## Core entities

| Term | Meaning |
|---|---|
| **Customer** | A person eligible to purchase phones and plans. Has an `eligibilityScore` 0–100. |
| **Plan** | A monthly service plan (`POSTPAID` or `PREPAID`). May `requires5g`. |
| **Phone** | A device offered for sale. May `supports5g`. |
| **Order** | A `Customer` + `Phone` + `Plan` triple. Lifecycle: `CREATED` → `CONFIRMED` → (terminal) or `CREATED` → `CANCELLED`. |

## Business rules (encoded in services)

| Rule ID | Rule | Where enforced |
|---|---|---|
| BR-01 | Postpaid plans require `eligibilityScore >= 60`. | `OrderService.createOrder` |
| BR-02 | A plan with `requires5g = true` can only be ordered with a phone where `supports5g = true`. | `OrderService.createOrder` (currently NOT enforced — see COMM-101) |
| BR-03 | An order can only be cancelled while in `CREATED` state. | (not yet implemented — see COMM-102) |

## Channel context (for prompts)
The Commerce API is consumed by:
- **Digital** (att.com web/mobile) — high volume, latency-sensitive.
- **Retail** (in-store rep tools) — lower volume, accuracy-sensitive.
- **Call Center** (agent desktop) — lowest volume, error messages must be human-readable for agents reading them aloud.

When generating error messages, default to call-center-readable English (no codes-only). The `code` field is for machines; the `message` field is for humans.

## Naming conventions
- Money fields are `BigDecimal` and named `<thing>PriceUsd`.
- Identifiers are `Long` (DB-generated).
- Booleans use `is<Property>` getters (e.g. `isSupports5g`).
- Time is `Instant` (UTC). No `LocalDateTime` in entities.
