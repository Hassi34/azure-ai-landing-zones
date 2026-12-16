# ADR-0256: Budget module: subscription budget plus a daily anomaly alert, sent to Owners and a mailbox

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — modules |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0062: Budget and alerts per subscription](ADR-0062-budget-and-alerts-per-subscription.md)<br>[platform ADR-0078: Budget amounts per subscription](ADR-0078-budget-amounts-per-subscription.md)<br>[platform ADR-0088: Shared modules: naming, tags, private-endpoint, subnet-baseline, budget](ADR-0088-shared-modules-naming-tags-private-endpoint-subnet-baseline.md) |

## Context and problem statement

ADR-0062 wants 50/80/100% budget alerts to Platform-Owners and FinOps-Readers plus cost anomaly alerts. Both groups are security groups without mail; anomaly alerts only accept email addresses.

## Considered options

- **Owner role + alert mailbox** (chosen) — budget `contactRoles = [Owner]` (the ALZ Deploy-Budget pattern) and `contactEmails`; anomaly alert to the same mailbox
- **Action group** — an extra resource per subscription, still needs addresses
- **Roles only** — anomaly alerts can't use roles

## Decision outcome

Chosen option: **Owner role + alert mailbox**.

`modules/budget` creates `Microsoft.Consumption/budgets` (actual 50/80/100% by default, optional forecast
thresholds, at most five) and a `Microsoft.CostManagement/scheduledActions` InsightAlert (daily, five-year
schedule by default) with AzAPI and an explicit subscription scope, so one root can manage budgets in many
subscriptions. The start date is fixed to the first day of the month the budget is created. Vending passes
the amounts of ADR-0078, `contact_roles = ["Owner"]` and `cost_alert_emails` from `vending.tfvars`.

### Consequences

- Good: Free; works without mail-enabled groups; one module for platform and vending.
- Bad: A mailbox address is kept in tfvars; whether role-based budget mail reaches group-assigned Owners isn't documented, so the mailbox is the reliable path.
