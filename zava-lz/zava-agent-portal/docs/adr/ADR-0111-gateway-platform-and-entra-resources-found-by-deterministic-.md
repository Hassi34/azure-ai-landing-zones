# ADR-0111: Gateway, platform and Entra resources found by deterministic name

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — infrastructure |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0080: Layers find each other by deterministic names and data lookups](../../../zava-platform/docs/adr/ADR-0080-layers-find-each-other-by-deterministic-names-and-data-looku.md)<br>[platform ADR-0123: Rights outside a landing zone's subscription are declared in its definition and granted by vending](../../../zava-platform/docs/adr/ADR-0123-cross-landing-zone-access-granted-by-vending.md)<br>[portal ADR-0103: Agent list from API Center filtered by the user's gateway app roles](ADR-0103-agent-list-from-api-center-filtered-by-the-user-s-gateway-ap.md) |

## Context and problem statement

The portal needs the gateway URL, API Center, Key Vault and trace workspace of its environment, the hub AMPLS,
and the client IDs of `app-portal-<env>` and `app-aigw-<env>`. Layers find each other by name, never by
remote state (platform ADR-0080).

## Considered options

- **Subscriptions by display name, names from the shared naming module, AzAPI/azuread data sources; IDs overridable** (chosen)
- **Values in tfvars**
- **terraform_remote_state**

## Decision outcome

Chosen option: **Subscriptions by display name, names from the shared naming module, AzAPI/azuread data sources; IDs overridable**.

- `sub-aigw-<env>` and `sub-platform` are found with `azurerm_subscriptions` (display name, this tenant only).
- The gateway's names come from `modules/naming` seeded with `sub-aigw-<env>`'s ID (`apim-`, `apic-`,
  `kv-aigw-<env>-eus2-<sfx>`); the trace workspace and AMPLS have fixed names. AzAPI data sources read them by
  full ID (APIM `gatewayUrl`, Key Vault `vaultUri`).
- `app-portal-<env>` and `app-aigw-<env>` are read with `azuread_application` by display name — needs Graph
  `Application.Read.All` for the portal's pipeline identities, or set `var.entra` client IDs.
- `var.gateway.subscription_id`, `var.monitoring.platform_subscription_id` and `var.entra` skip the lookups;
  preconditions explain a missing subscription.

### Consequences

- Good: No IDs committed; one variable (`environment`) per tfvars file.
- Good: Fails early with a clear message.
- Bad: The portal can't plan before the gateway exists (its resources are read).
- Bad: Cross-subscription reads need vending's `access` grants (hand-over).
