# ADR-0126: Build agents in sub-canary while sub-platform is a free trial

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-27 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (OD-53, 2026-11-27) |
| Amends | platform ADR-0094, ADR-0095 (the shared Managed DevOps Pool in sub-platform) |
| Related | [platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md)<br>[platform ADR-0083: bootstrap phase 2, private build agents](README.md) |

## Context and problem statement

The first bootstrap apply failed on the Managed DevOps Pool: `InsufficientCoreQuota … current limit of 0 for SKU
family standardDADSv5Family in region eastus2`. Managed DevOps Pools has its own quota per VM family (Quotas →
Managed DevOps Pools). In sub-platform, a free trial, every one of its 160 families shows 0 in East US 2, and the
portal says "sub-platform is not eligible for quota adjustment. Consider upgrading your subscription." A different
VM size therefore can't help.

## Considered options

- **Pool, Dev Center and project in sub-canary** (chosen) — sub-canary is pay-as-you-go, so it can get quota.
- **Upgrade sub-platform to pay-as-you-go, then request 4 cores** — no design change; the owner kept the trial for now.

## Decision outcome

Chosen option: **Pool, Dev Center and project in sub-canary**, as one setting.

- `managed_devops_pool.subscription` (`canary` | `platform`, default `canary`) picks the subscription through the
  `azurerm.pool` / `azapi.pool` provider aliases. The pool, Dev Center and project move to `rg-devops-pool-eus2-001`
  there; Microsoft.DevCenter and Microsoft.DevOpsInfrastructure are registered in that subscription.
- `rg-devops-eus2-001` with the DevOps spoke (VNet, NSG) stays in sub-platform, inside the platform IP pool.
- Names stay: `dc-devops-eus2-001`, `dcp-devops-eus2-001`, `mdp-devops-eus2-001` (the pipelines use the pool name).
- Switching back after sub-platform is upgraded and has quota: `subscription = "platform"`; the next apply moves them.

### Consequences

- Good: bootstrap completes on the trial; agent minutes (cents per job) are billed to sub-canary, not the credit.
- Bad: the canary subscription, meant for policy tests, now also hosts the shared build agents: canary policy changes
  (enforcement, tags) can affect them, and sub-canary can't be torn down freely.
- Bad: phase 2 attaches the pool to the agents subnet of the DevOps spoke in **another** subscription. Microsoft
  documents only that the pool and VNet must share a region; the subnet is passed by full ID and the DevOpsInfrastructure
  principal needs Reader + Network Contributor on the VNet, so cross-subscription should work but is unverified.
  Fallback: move the spoke to sub-canary as well, or upgrade sub-platform and set `subscription = "platform"`.
- Bad: sub-canary's own Managed DevOps Pools quota is unknown until Microsoft.DevOpsInfrastructure is registered there;
  if it is below 4 cores of DADSv5, request an adjustment (pay-as-you-go is eligible) before the apply.
