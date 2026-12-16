# ADR-0100: Gateway names come from a wrapper over the shared naming module, with the healthcare tag set

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — gateway |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0020: CAF naming with a short suffix only where uniqueness requires](../../../zava-platform/docs/adr/ADR-0020-caf-naming-with-a-short-suffix-only-where-uniqueness-require.md)<br>[platform ADR-0058: Short codes for regions, workloads and subscriptions](../../../zava-platform/docs/adr/ADR-0058-short-codes-for-regions-workloads-and-subscriptions.md)<br>[platform ADR-0021: Healthcare tag set, enforced by policy](../../../zava-platform/docs/adr/ADR-0021-healthcare-tag-set-enforced-by-policy.md)<br>[ai-platform ADR-0001: Fork the upstream AI gateway landing zone at a pinned release](ADR-0001-fork-the-upstream-ai-gateway-landing-zone-at-a-pinned-releas.md) |

## Context and problem statement

Upstream names resources `<prefix>-<workload>-<env>[-<seed>]` in its own naming module, which every stack calls from an identical `naming.tf` so stacks find each other by name. Zava names follow `<type>-<workload>-<env>-<region>-<nnn>` with a short suffix only for globally unique names (platform ADR-0020, ADR-0058), from `zava-platform/modules/naming`, and every resource carries the healthcare tag set (platform ADR-0021). The shared module only has abbreviations for a few resource types.

## Considered options

- **Wrapper keeping upstream's output keys** (chosen) — `gateway/modules/naming` calls the shared module and builds every gateway name from its region code, instance and suffix
- **Edit every stack to call the shared module directly**
- **Extend the shared module with all gateway types** — a change to another team's module

## Decision outcome

Chosen option: **Wrapper keeping upstream's output keys**.

- `gateway/modules/naming` calls `../../../../zava-platform/modules/naming` (relative path for now, a
  prefixed git tag later — platform ADR-0089) with workload `aigw`, the environment, `eastus2` and the
  subscription ID as seed. It returns upstream's keys (`names.apim`, `names.key_vault`, ...), so the stacks
  are unchanged.
- Non-unique names: `<abbr>-aigw-<env>-eus2-001[-<purpose>]`, e.g. `rg-aigw-dev-eus2-001`,
  `vnet-aigw-dev-eus2-001`, `snet-aigw-dev-eus2-001-apim`, `id-aigw-dev-eus2-001-apim`,
  `appi-aigw-dev-eus2-001-apim`; private endpoints `pep-<resource>`; NSGs and route tables follow their
  subnet (`nsg-aigw-dev-eus2-001-apim`).
- Globally unique names replace the instance with the shared 4-character suffix:
  `apim-aigw-dev-eus2-<sfx>`, `kv-aigw-dev-eus2-<sfx>`, `cosmos-…`, `evhns-…`, `logic-…`, `apic-…`,
  `aif-aigw-dev-eus2-<sfx>` (Foundry), storage `staigwdeveus2logic<sfx>`.
- The AI trace workspace is `log-aigw-trace-<env>-eus2-001` (agent landing zones bind to it by name,
  ai-platform ADR-0027); the gateway app is `app-aigw-<env>` (platform ADR-0108).
- `naming.tf` (identical in every stack) also calls `zava-platform/modules/tags`: Owner
  AI-Platform-Ops, CostCenter ai-platform, Application ai-gateway, DataClassification PHI (PHI passes
  through the gateway before anonymisation), Criticality Tier1 prod / Tier2 dev (platform ADR-0063),
  ComplianceScope HIPAA, ManagedBy `zava-ai-platform/gateway/stacks/<stack>`. Extra tags can't
  override them. Upstream's lower-case `workload`/`environment`/`stack`/`managed-by` tags are gone.

### Consequences

- Good: One naming formula for every layer; stacks still find each other without remote state.
- Good: Tests pin the names (`modules/naming/tests`), so a change is visible as a breaking change.
- Bad: The shared module lacks abbreviations for APIM, Cosmos DB, Event Hub, Foundry, API Center, Logic App and others; the wrapper adds them locally until the shared module has them.
- Bad: `scripts/gateway_env.py` repeats the formula for the Python tooling and must be kept in sync.
