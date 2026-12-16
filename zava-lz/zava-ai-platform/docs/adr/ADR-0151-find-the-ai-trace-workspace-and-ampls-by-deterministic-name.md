# ADR-0151: Find the AI trace workspace and AMPLS by deterministic name across subscriptions

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | platform ADR-0080: deterministic names and data lookups<br>platform ADR-0120: one platform subscription<br>ai-platform ADR-0027: AI trace workspace per environment<br>platform ADR-0046 / ADR-0071: hub AMPLS |

## Context and problem statement

The template needs the AI trace workspace of its environment (gateway subscription) and the hub AMPLS (platform subscription). Subscription IDs are not committed anywhere; remote state is not used.

## Considered options

- **Look up by subscription display name + deterministic resource names, with ID overrides** (chosen)
- **Pass resource IDs as tfvars**
- **Provider aliases per subscription**

## Decision outcome

Chosen option: **Look up by subscription display name + deterministic resource names, with ID overrides**.

- `data.azurerm_subscriptions` finds `sub-aigw-<env>` and `sub-platform` by display name, keeping only
  subscriptions of the signed-in tenant (the operator's account also sees another tenant).
- `data.azapi_resource` reads `log-aigw-trace-<env>-eus2-001` in `rg-aigw-<env>-eus2-001` and
  `ampls-hub-eus2-001` in `rg-hub-eus2-001` by full resource ID — AzAPI needs no provider alias for
  other subscriptions. Names confirmed by the gateway and platform sessions.
- Every lookup can be replaced by `subscription_id` or a full `resource_id`; AMPLS can be disabled.
- The vended spoke VNet and route table are module inputs (IDs); the consuming root looks them up by name
  (`vnet-<wl>-<env>-eus2-001`, `rt-<wl>-<env>-eus2-001` in `rg-<wl>-network-<env>-eus2-001`). The workload
  resource group `rg-<wl>-<env>-eus2-001` is created by vending and read by name (the AI gateway uses the
  same contract); `resource_group.create = true` is the escape hatch.

### Consequences

- Good: No IDs in code; one place per layer defines a name.
- Bad: Plan identities need Reader on the gateway and platform subscriptions (or on the two resources); a renamed workspace or scope breaks plans until the default is updated.
