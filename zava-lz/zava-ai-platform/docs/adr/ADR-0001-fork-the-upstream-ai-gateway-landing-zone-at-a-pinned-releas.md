# ADR-0001: Fork the upstream AI gateway landing zone at a pinned release

| | |
|---|---|
| Status | Accepted — amended by [ai-platform ADR-0030: Fork keeps network, app-hosting, platform, gateway-config, llm-backend-onboarding, access-contracts](ADR-0030-fork-keeps-network-app-hosting-platform-gateway-config-llm-b.md) |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0024: Monthly review of upstream releases](../../../zava-platform/docs/adr/ADR-0024-monthly-review-of-upstream-releases.md)<br>[platform ADR-0020: CAF naming with a short suffix only where uniqueness requires](../../../zava-platform/docs/adr/ADR-0020-caf-naming-with-a-short-suffix-only-where-uniqueness-require.md)<br>[platform ADR-0009: Azure Repos and Azure DevOps Pipelines](../../../zava-platform/docs/adr/ADR-0009-azure-repos-and-azure-devops-pipelines.md) |

## Context and problem statement

`Azure/terraform-ai-gateway-landing-zone` (Terraform port of AI Citadel Governance Hub) is AVM-based,
split into independently applied stacks (bootstrap, identity, network, app-hosting, platform,
gateway-config, llm-backend-onboarding, access-contracts) and already supports an ALZ Corp spoke.

## Considered options

- **Fork and adapt** (chosen) — copy a pinned release, keep the stack model, adapt pipelines, naming and policy
- **Consume as-is** — upstream at a pinned tag, tfvars only
- **Re-author** — own Terraform using it as reference

## Decision outcome

Chosen option: **Fork and adapt**.

A pinned upstream release is copied into `ai-gateway-landing-zone/` and becomes ours. Kept: the stack
model, deterministic-name lookups between stacks, write-only secret handling, policy fragments.
Adapted: GitHub workflows → Azure DevOps pipelines, upstream naming → the shared naming module,
bootstrap and identity stacks → replaced by `bootstrap/` and the platform identity stack, defaults →
the gateway ADRs below. The upstream commit is recorded, and upstream releases are reviewed monthly.

### Consequences

- Good: Proven gateway logic (routing, contracts, PII, usage) without rewriting it.
- Bad: Fork drift: upstream fixes must be merged by hand.

## Open follow-ups (not decided here)

- Resolved: Which stacks are dropped versus kept (`bootstrap`, `identity`, `app-hosting`) once the fork is reviewed — OD-27. (OD-27 → [ai-platform ADR-0030: Fork keeps network, app-hosting, platform, gateway-config, llm-backend-onboarding, access-contracts](ADR-0030-fork-keeps-network-app-hosting-platform-gateway-config-llm-b.md))
