# ADR-0097: Platform identities get custom roles at the Tenant Root Group

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0103: Platform grants vending scoped rights on landing-zone management groups](ADR-0103-platform-grants-vending-scoped-rights-on-landing-zone-manage.md)<br>[platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |

## Context and problem statement

The platform apply identity creates the management group tree, policies and role assignments.

## Considered options

- **Custom writer at tenant root** (chosen)
- **Pre-created root MGs**
- **Owner at tenant root**

## Decision outcome

Chosen option: **Custom writer at tenant root**.

Following the ALZ accelerator pattern:
- Platform apply (canary, prod): custom **management group contributor** role at the Tenant Root Group
  (management groups, subscription placement, policy, role definitions/assignments, MG diagnostics) and a
  custom **subscription owner** role on its platform subscriptions (prod: `sub-mgmt`, `sub-hub`,
  `sub-identity`, `sub-security`; canary: `sub-canary`).
- Platform plan and vending plan: custom **reader** role at the Tenant Root Group.

### Consequences

- Good: Matches what the ALZ modules expect.
- Bad: Tenant-root rights are powerful; protected by approvals and the plan/apply split.

## Open follow-ups (not decided here)

- Resolved: Azure rights of the vending apply identity on landing-zone management groups — OD-48. (OD-48 → [platform ADR-0103: Platform grants vending scoped rights on landing-zone management groups](ADR-0103-platform-grants-vending-scoped-rights-on-landing-zone-manage.md))
