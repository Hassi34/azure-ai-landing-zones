# ADR-0084: Hub subnet layout and jumpbox

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-36 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0070: Bastion Basic and a Windows jumpbox](ADR-0070-bastion-basic-and-a-windows-jumpbox.md) |

## Context and problem statement

The hub /22 (10.100.0.0/22) and the jumpbox needed concrete values.

## Considered options

- **Proposed layout** (chosen)
- **No GatewaySubnet**
- **Windows 11 jumpbox**

## Decision outcome

Chosen option: **Proposed layout**.

| Subnet | Size |
|---|---|
| AzureFirewallSubnet | /26 |
| AzureFirewallManagementSubnet (Basic needs it) | /26 |
| AzureBastionSubnet | /26 |
| GatewaySubnet (reserved, no gateway) | /27 |
| DNS resolver inbound | /28 |
| DNS resolver outbound | /28 |
| Jumpbox | /28 |
| Hub private endpoints (AMPLS) | /27 |
| spare | rest |

Jumpbox: Windows Server (Azure Edition), B2s-class VM, Entra sign-in, auto-shutdown.

### Consequences

- Good: Room reserved for a future VPN/ExpressRoute gateway.
- Bad: Exact addresses inside the /22 are assigned in code.
