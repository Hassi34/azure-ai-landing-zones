# ADR-0027: Build the platform with the ALZ IaC Accelerator (Terraform, AVM)

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0028: Policy as code through the ALZ Terraform path](ADR-0028-policy-as-code-through-the-alz-terraform-path.md)<br>[platform ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups](ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md)<br>[platform ADR-0009: Azure Repos and Azure DevOps Pipelines](ADR-0009-azure-repos-and-azure-devops-pipelines.md) |

## Context and problem statement

Enterprise-Scale is ARM/portal-based and can't be deployed with Terraform. The `caf-enterprise-scale`
Terraform module was archived in August 2026. The current Microsoft path is the ALZ IaC Accelerator with
the `platform_landing_zone` starter module on Azure Verified Modules (`avm-ptn-alz`,
`avm-ptn-alz-management`, `avm-ptn-alz-connectivity-hub-and-spoke-vnet`).

## Considered options

- **ALZ Accelerator** (chosen) — generate the starter module and pipelines, then own and customise the code
- **Hand-compose AVM modules** — write our own roots calling the same pattern modules
- **Raw azurerm resources** — no pattern modules

## Decision outcome

Chosen option: **ALZ Accelerator**.

The platform layer starts from the accelerator's Terraform `platform_landing_zone` starter module
targeting Azure DevOps. The generated code is committed to `platform-landing-zone/` and becomes ours:
customised to the ADRs in this repository and in `docs/adr`.

### Consequences

- Good: Aligned with what enterprises (and likely the hospital) deploy; pattern modules carry Microsoft's defaults.
- Bad: Generated code must be read and understood before it is trusted; upstream changes arrive as new starter versions.
