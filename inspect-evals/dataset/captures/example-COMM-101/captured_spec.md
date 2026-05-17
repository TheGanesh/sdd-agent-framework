# SDD Spec — COMM-101 (captured from Windsurf /plan slash command)

> Example capture. Replace this file with the real output of running /plan in
> Windsurf for ticket COMM-101. Rename the parent directory from
> `example-COMM-101` to `COMM-101` to make this capture active.

## Story
- **JIRA ID:** COMM-101
- **Type:** Bug

## 1. Outcomes
- AC1: POST /api/orders returns 422 with code INCOMPATIBLE_PHONE_PLAN when 5G plan + non-5G phone.
- AC2: Order not persisted.
- AC3: Existing combinations still succeed.
- AC4: Unit test for the rejection path.

## 5. Task Breakdown
| File | Change |
|------|--------|
| app/src/main/java/com/example/commerce/service/OrderService.java | Add 5G compatibility check. |
| app/src/test/java/com/example/commerce/service/OrderServiceTest.java | Add createOrder_rejects5gPlanWithNon5gPhone test. |

## 6. Verification
- mvn -f app/pom.xml verify passes
- New test asserts BusinessRuleException with code INCOMPATIBLE_PHONE_PLAN
