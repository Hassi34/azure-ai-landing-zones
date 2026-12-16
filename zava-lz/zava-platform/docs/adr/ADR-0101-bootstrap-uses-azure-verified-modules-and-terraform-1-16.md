# ADR-0101: Bootstrap uses Azure Verified Modules and Terraform 1.16

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |

## Context and problem statement

Coding style for bootstrap.

## Considered options

- **AVM modules + Terraform 1.16** (chosen)
- **Plain resources only**

## Decision outcome

Chosen option: **AVM modules + Terraform 1.16**.

AVM modules where they exist (storage account, managed identity, virtual network, network security group, Managed DevOps Pool); plain `azurerm`/`azapi`/`azuread`/`azuredevops` resources otherwise. `.terraform-version` 1.16.5; `required_version = "~> 1.14"`.

### Consequences

- Good: Same style as the accelerator and gateway code.
- Bad: More module versions to track.
