# ADR-0206: Vending's rights: landing-zone owner role, hub peering role, IP pool roles

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0103: Platform grants vending scoped rights on landing-zone management groups](ADR-0103-platform-grants-vending-scoped-rights-on-landing-zone-manage.md)<br>[platform ADR-0102: Vending's apply identity is an Azure DevOps project administrator](ADR-0102-vending-s-apply-identity-is-an-azure-devops-project-administ.md) |

## Context and problem statement

platform ADR-0103 grants vending scoped rights once the management groups exist. The vending session listed the operations it performs.

## Considered options

- **Custom + built-in roles, scoped** (chosen)
- **Owner on the landing-zone groups**

## Decision outcome

Chosen option: **Custom + built-in roles, scoped**.

- Governance: custom **Zava Landing Zone Owner** (`*` except policy, policy exemptions, role definitions,
  management group write/delete/settings and hybrid networking) assigned to `id-vending-apply-<env>` on
  `zava-landingzones` and `zava-ai-platform` (canary: their `-canary` twins).
- Connectivity: custom **Zava Hub Peering** (VNet read, peer, peerings read/write/delete) on the hub
  VNet; built-in **IPAM Pool User** on `ipam-nonprod-eus2` (prod and canary) and `ipam-prod-eus2` (prod);
  built-in **Network Manager Read** on the network manager.
- Identities are found by name in bootstrap's resource group (platform ADR-0080).

### Consequences

- Good: Vending can't change policy, management groups or the hub beyond peering.
- Bad: Vending runs only after governance and connectivity have applied once.
