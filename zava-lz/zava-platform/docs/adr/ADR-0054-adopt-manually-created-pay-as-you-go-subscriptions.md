# ADR-0054: Adopt manually created pay-as-you-go subscriptions

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0087: Billing account is MOSP pay-as-you-go: manual subscription creation stays](ADR-0087-billing-account-is-mosp-pay-as-you-go-manual-subscription-cr.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — vending |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0019: Nine subscriptions, created manually under pay-as-you-go billing](ADR-0019-nine-subscriptions-created-manually-under-pay-as-you-go-bill.md)<br>[platform ADR-0055: Vending creates the spoke VNet, peering and route table](ADR-0055-vending-creates-the-spoke-vnet-peering-and-route-table.md) |

## Context and problem statement

Pay-as-you-go billing can't create subscriptions from code.

## Considered options

- **Adopt existing subscriptions** (chosen) — created by hand, then configured by Terraform
- **Programmatic creation** — needs EA/MCA/MPA

## Decision outcome

Chosen option: **Adopt existing subscriptions**.

Landing-zone subscriptions are created by hand. `subscription-vending` then takes them over by ID:
management group placement, mandatory tags, spoke networking and RBAC for the landing zone's groups.
The module interface stays compatible with `avm-ptn-alz-sub-vending` so programmatic creation can be
switched on if billing allows it.

### Consequences

- Good: Works with the current billing account.
- Bad: Manual step per subscription.

## Open follow-ups (not decided here)

- Resolved: Budgets and cost alerts per subscription (not decided) — OD-06. (OD-06 → [platform ADR-0062: Budget and alerts per subscription](ADR-0062-budget-and-alerts-per-subscription.md))
