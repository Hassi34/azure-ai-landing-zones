# ADR-0217: Jumpbox as plain azurerm resources on a B2s VM

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0040: Central Bastion and jumpbox for admin access](ADR-0040-central-bastion-and-jumpbox-for-admin-access.md)<br>[platform ADR-0070: Bastion Basic and a Windows jumpbox](ADR-0070-bastion-basic-and-a-windows-jumpbox.md)<br>[platform ADR-0084: Hub subnet layout and jumpbox](ADR-0084-hub-subnet-layout-and-jumpbox.md)<br>[platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) |

## Context and problem statement

The jumpbox is one toggled VM (platform ADR-0070, ADR-0084).

## Considered options

- **Plain azurerm resources**
- **AVM virtual machine module**

## Decision outcome

Chosen option: **Plain azurerm resources**.

Windows Server 2022 Datacenter Azure Edition (small disk), Standard_B2s, StandardSSD OS disk, trusted launch, hotpatch, system identity, AADLoginForWindows, Virtual Machine Administrator Login for listed persona groups, daily shutdown 19:00 Eastern, no public IP, tag `Backup = Excluded`. The local admin password is random, kept only in state.

### Consequences

- Good: One `count` toggles the whole jumpbox; no Key Vault needed.
- Bad: B2s uses 2 of the free trial's regional vCPUs, which the Managed DevOps Pool also needs (platform ADR-0120).
