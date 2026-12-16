# ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0076: Tailored policy content for the ai-platform and corp-phi archetypes](ADR-0076-tailored-policy-content-for-the-ai-platform-and-corp-phi-arc.md)<br>[platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0014: Canary management group tree for the platform; dev and prod for workloads](ADR-0014-canary-management-group-tree-for-the-platform-dev-and-prod-f.md)<br>[platform ADR-0019: Nine subscriptions, created manually under pay-as-you-go billing](ADR-0019-nine-subscriptions-created-manually-under-pay-as-you-go-bill.md)<br>[platform ADR-0028: Policy as code through the ALZ Terraform path](ADR-0028-policy-as-code-through-the-alz-terraform-path.md) |

## Context and problem statement

Microsoft's guidance is to add management groups only where policy differs. The AI gateway is a
shared service operated like a platform capability; applications processing PHI need stricter policy.

## Considered options

- **AI platform + PHI MG** (chosen) — `ai-platform` under Platform for the gateway; `corp-phi` under Landing Zones
- **Pure ALZ** — gateway and apps as ordinary Corp landing zones
- **Corp-AI MG**
- **Corp-AI + PHI**
- **Keep Local MG** — Azure Local / edge landing zone

## Decision outcome

Chosen option: **AI platform + PHI MG**.

```text
Tenant Root Group
└── zava                    "Zava"
    ├── zava-platform
    │   ├── zava-management
    │   ├── zava-connectivity
    │   ├── zava-identity
    │   ├── zava-security
    │   └── zava-ai-platform        AI gateway (dev, prod)
    ├── zava-landingzones
    │   ├── zava-corp
    │   ├── zava-corp-phi           PHI workloads (staff knowledge assistant)
    │   └── zava-online             agent portal
    ├── zava-sandbox
    └── zava-decommissioned
```
No `Local` management group. A canary copy of the hierarchy exists for policy testing.

### Consequences

- Good: Policy differences for the gateway and PHI workloads have their own scopes.
- Bad: Two custom archetypes to maintain on top of the ALZ Library.

## Open follow-ups (not decided here)

- Resolved: Exact policy content of the `ai-platform` and `corp-phi` archetypes beyond the decisions recorded here — OD-30. (OD-30 → [platform ADR-0076: Tailored policy content for the ai-platform and corp-phi archetypes](ADR-0076-tailored-policy-content-for-the-ai-platform-and-corp-phi-arc.md))
- Resolved: Canary tree names — OD-04. (OD-04 → [platform ADR-0068: Canary tree zava-canary with one canary subscription](ADR-0068-canary-tree-zava-canary-with-one-canary-subscription.md))
