# ADR-0019: Nine subscriptions, created manually under pay-as-you-go billing

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0068: Canary tree zava-canary with one canary subscription](ADR-0068-canary-tree-zava-canary-with-one-canary-subscription.md)<br>[platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups](ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md)<br>[platform ADR-0054: Adopt manually created pay-as-you-go subscriptions](ADR-0054-adopt-manually-created-pay-as-you-go-subscriptions.md) |

## Context and problem statement

Billing is pay-as-you-go, so subscriptions can't be created from code (that needs EA, MCA or MPA);
they are created in the portal and then configured by Terraform. The full ALZ split was chosen, plus
a subscription for the public agent portal.

## Considered options

- **Full split (~8) + portal** (chosen) — Management, Connectivity, Identity, Security, AI gateway dev/prod, app dev/prod, portal
- **Balanced (~5)**
- **Minimal (~3)**

## Decision outcome

Chosen option: **Full split (~8) + portal**.

| # | Subscription | Management group |
|---|---|---|
| 1 | Management | Platform / Management |
| 2 | Connectivity | Platform / Connectivity |
| 3 | Identity | Platform / Identity |
| 4 | Security | Platform / Security |
| 5 | AI gateway — dev | Platform / AI platform |
| 6 | AI gateway — prod | Platform / AI platform |
| 7 | Staff knowledge assistant — dev | Landing zones / Corp-PHI |
| 8 | Staff knowledge assistant — prod | Landing zones / Corp-PHI |
| 9 | Agent portal (prod, with a dev environment) | Landing zones / Online |

Each is created by hand, then adopted by `platform-landing-zone` (platform subscriptions) or
`subscription-vending` (all others).

### Consequences

- Good: Mirrors a real hospital split; clean RBAC and cost boundaries.
- Bad: Manual creation step; Identity and Security subscriptions start with little in them.

## Open follow-ups (not decided here)

- Resolved: Whether the billing account is actually an MCA (individual) underneath, which would allow programmatic creation (check Cost Management + Billing → Billing scopes) — OD-46. (OD-46 → [platform ADR-0087: Billing account is MOSP pay-as-you-go: manual subscription creation stays](ADR-0087-billing-account-is-mosp-pay-as-you-go-manual-subscription-cr.md))
- Resolved: Contents of the Identity and Security subscriptions — OD-05. (OD-05 → [platform ADR-0069: Identity and Security subscriptions are governed placeholders](ADR-0069-identity-and-security-subscriptions-are-governed-placeholder.md))
- Resolved: Subscription display names — OD-22. (OD-22 → [platform ADR-0058: Short codes for regions, workloads and subscriptions](ADR-0058-short-codes-for-regions-workloads-and-subscriptions.md))
