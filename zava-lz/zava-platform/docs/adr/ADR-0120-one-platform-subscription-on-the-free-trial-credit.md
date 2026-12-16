# ADR-0120: One platform subscription on the free-trial credit

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (chose the option); ALZ single-platform-subscription structure applied by Claude |
| Amends | [platform ADR-0019: Nine subscriptions, created manually under pay-as-you-go billing](ADR-0019-nine-subscriptions-created-manually-under-pay-as-you-go-bill.md)<br>[platform ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups](ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md)<br>[platform ADR-0069: Identity and Security subscriptions are governed placeholders](ADR-0069-identity-and-security-subscriptions-are-governed-placeholder.md)<br>[platform ADR-0078: Budget amounts per subscription](ADR-0078-budget-amounts-per-subscription.md)<br>[platform ADR-0081: No environment suffix for single-purpose subscriptions](ADR-0081-no-environment-suffix-for-single-purpose-subscriptions.md)<br>[platform ADR-0092: Bootstrap and platform-layer state accounts live in sub-mgmt, one per layer](ADR-0092-bootstrap-and-platform-layer-state-accounts-live-in-sub-mgmt.md)<br>[platform ADR-0097: Platform identities get custom roles at the Tenant Root Group](ADR-0097-platform-identities-get-custom-roles-at-the-tenant-root-grou.md)<br>[platform ADR-0068: Canary tree zava-canary with one canary subscription](ADR-0068-canary-tree-zava-canary-with-one-canary-subscription.md) |

## Context and problem statement

The owner's `john.doe@contoso.com` account came with "Azure subscription 1"
(`22222222-2222-4222-8222-222222222222`), an Azure Free Trial with $200 credit (about 30 days, spending
limit on). The owner wants most lab cost on that credit. A subscription sits in exactly one management
group, so it can't serve several landing zones without breaking their guardrails. Microsoft's landing zone
template supports a single platform subscription ("lite"): the Management, Connectivity, Identity and
Security child management groups aren't created, the one subscription sits in the Platform management
group, and their policies are assigned there.

## Considered options

- **Trial = single platform subscription** (chosen) — management, connectivity, identity and security together
- **Hub + AI gateway in the trial** — gateway loses its ai-platform guardrails
- **Everything in one subscription** — no landing-zone isolation

## Decision outcome

Chosen option: **Trial = single platform subscription**.

- `22222222-2222-4222-8222-222222222222` becomes **`sub-platform`**: state accounts, pipeline identities,
  DevOps spoke and agent pool (bootstrap), central Log Analytics, hub, firewall, DNS, Bastion, AMPLS, AVNM.
- Management groups follow the ALZ lite pattern: `zava-platform` holds `sub-platform` directly and
  carries the management/connectivity/identity policies; no `zava-management`, `-connectivity`,
  `-identity`, `-security` groups. `zava-ai-platform` stays under Platform for the gateway
  subscriptions. The canary tree mirrors this.
- Subscriptions drop from 10 to 7: `sub-platform`, `sub-aigw-dev`, `sub-aigw-prod`, `sub-ska-dev`,
  `sub-ska-prod`, `sub-portal`, `sub-canary`.
- Budget for `sub-platform`: $420 (the sum of the four former platform budgets).
- When the trial ends, upgrade it to pay-as-you-go; the subscription and everything in it stays.

### Consequences

- Good: Most steady lab cost (hub, logs, build agents) runs on the credit.
- Good: Microsoft-supported structure; landing zones keep their own subscriptions and guardrails.
- Bad: No subscription boundary between management, connectivity and identity resources.
- Bad: Free-trial quotas are low (e.g. compute, Managed DevOps Pools) and the spending limit stops resources when the credit runs out.
