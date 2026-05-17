# Compliance Rules (Commerce API)

These rules apply to a regulated telecom commerce domain. The Planner must list every applicable rule in spec section 3 (Constraints). The Verifier rejects any PR that violates a rule, regardless of test pass/fail.

## CPNI (Customer Proprietary Network Information)

| Rule ID | Rule | What this means in code |
|---|---|---|
| CPNI-01 | Never log a customer's full name, email, phone number, or address. | If you must log a customer, log only `customerId`. |
| CPNI-02 | Never include CPNI fields in error messages returned to clients. | Error messages may mention `customerId` but not name/email. |
| CPNI-03 | Never include CPNI fields in URL path or query parameters. | Use `POST` with body for any operation that accepts customer data. |

## Payment data (PCI-DSS)

| Rule ID | Rule | What this means in code |
|---|---|---|
| PCI-01 | Never store, log, or return a full credit card number, CVV, or expiry. | If a payment integration is added, accept tokenized references only. |
| PCI-02 | Payment-related code lives in a `payment` package and requires manual review (not agent-only). | Agent may not modify files under `com.example.commerce.payment.*`. |

## Auditability (SOX-adjacent)

| Rule ID | Rule | What this means in code |
|---|---|---|
| AUD-01 | Every state-changing operation on an Order must be observable. | Service methods that change `Order.status` must publish an event or write a row to an audit table. (Not yet enforced — flag for future spec.) |
| AUD-02 | Every agent-generated PR must carry the `ai-generated` label. | Implementor enforces this when opening the PR. |

## How the agent uses this file

- **Planner:** scan the file paths in your Task Breakdown. For each path, check if any rule above applies. If yes, list the Rule ID in spec section 3 and explain how the change will comply.
- **Implementor:** before committing, search the diff for: full names, emails, card numbers, CVV. If found, remove and escalate.
- **Verifier:** for every rule listed in the spec section 3, confirm the diff complies. Independently re-check CPNI-01 and PCI-01 by scanning the diff for risky patterns.

## Risky patterns to scan for (regex hints for the Verifier)

```
log.*\b(getName|getEmail|getAddress|getPhoneNumber)\(
\b(card|cvv|cvc|pan)\b.*=.*"\d
"message".*getName\(\)
"message".*getEmail\(\)
```
