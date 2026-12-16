# ADR-0087: Billing account is MOSP pay-as-you-go: manual subscription creation stays

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — vending |
| Decided by | Zava owner (planning session) |
| Resolves | OD-46 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0054: Adopt manually created pay-as-you-go subscriptions](ADR-0054-adopt-manually-created-pay-as-you-go-subscriptions.md) |

## Context and problem statement

An MCA billing account would have allowed creating subscriptions from code.

## Considered options

- **Microsoft Online Services Program** (chosen) — classic pay-as-you-go
- **Microsoft Customer Agreement**

## Decision outcome

Chosen option: **Microsoft Online Services Program**.

The billing account is MOSP pay-as-you-go. Subscriptions stay manually created and adopted by Terraform; the sub-vending interface is kept so programmatic creation can be switched on at the hospital (EA/MCA).

### Consequences

- Good: Decision is now based on fact.
- Bad: Manual step remains for every new subscription.
