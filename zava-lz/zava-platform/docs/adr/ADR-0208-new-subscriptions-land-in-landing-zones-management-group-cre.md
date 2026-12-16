# ADR-0208: New subscriptions land in Landing Zones; management group creation needs authorization

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0103: Platform grants vending scoped rights on landing-zone management groups](ADR-0103-platform-grants-vending-scoped-rights-on-landing-zone-manage.md)<br>[platform ADR-0054: Adopt manually created pay-as-you-go subscriptions](ADR-0054-adopt-manually-created-pay-as-you-go-subscriptions.md) |

## Context and problem statement

Manually created subscriptions land in the Tenant Root Group, where vending has no rights (platform ADR-0103).

## Considered options

- **Default management group = zava-landingzones**
- **Leave tenant defaults**

## Decision outcome

Chosen option: **Default management group = zava-landingzones**.

Prod governance sets the tenant hierarchy settings: default management group `zava-landingzones`,
require authorization for management group creation. New subscriptions get landing-zone guardrails at once and
vending can adopt them. Subscriptions already in the Tenant Root Group must be moved once by hand.

### Consequences

- Good: CAF recommendation; vending needs no tenant-root rights.
- Bad: Tenant-wide setting owned by prod only.
