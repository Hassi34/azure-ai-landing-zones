# ADR-0216: ALZ lite policy placement at Platform

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md)<br>[platform ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups](ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md)<br>[platform ADR-0042: No DDoS Network Protection in the lab](ADR-0042-no-ddos-network-protection-in-the-lab.md) |

## Context and problem statement

With one platform subscription (platform ADR-0120) there are no Management, Connectivity, Identity or Security groups. Enterprise-Scale's `singlePlatformSubscriptionId` assigns their policies at Platform but leaves out Deny-Public-IP, which would block the firewall and Bastion.

## Considered options

- **Enterprise-Scale lite set**
- **Every child archetype at Platform**

## Decision outcome

Chosen option: **Enterprise-Scale lite set**.

`platform_custom` adds `Enable-DDoS-VNET` (effect Audit, platform ADR-0042), `Deny-MgmtPorts-Internet`,
`Deny-Subnet-Without-Nsg` (also excluding `AzureBastionSubnet` and `snet-hub-dns-in`, which the hub module
creates without an NSG) and `Deploy-VM-Backup` (VMs tagged `Backup = Excluded` skip it — the jumpbox is rebuilt
from code). Management and Security archetypes have no assignments.

### Consequences

- Good: Same structure Microsoft supports; hub resources stay deployable.
- Bad: Identity-only guardrails (Deny-Public-IP) are not applied to the platform subscription.
