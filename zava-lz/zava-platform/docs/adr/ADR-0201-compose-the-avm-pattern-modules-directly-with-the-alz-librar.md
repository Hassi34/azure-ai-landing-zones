# ADR-0201: Compose the AVM pattern modules directly with the ALZ Library

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0027: Build the platform with the ALZ IaC Accelerator (Terraform, AVM)](ADR-0027-build-the-platform-with-the-alz-iac-accelerator-terraform-av.md)<br>[platform ADR-0028: Policy as code through the ALZ Terraform path](ADR-0028-policy-as-code-through-the-alz-terraform-path.md)<br>[platform ADR-0101: Bootstrap uses Azure Verified Modules and Terraform 1.16](ADR-0101-bootstrap-uses-azure-verified-modules-and-terraform-1-16.md)<br>[platform ADR-0060: azurerm 4.x floor now; move to 5.x together later](ADR-0060-azurerm-4-x-floor-now-move-to-5-x-together-later.md) |

## Context and problem statement

platform ADR-0027 chose the ALZ accelerator's `platform_landing_zone` starter. Its config-templating layer (`custom_replacements` with `$${...}` tokens) exists to serve many scenarios from one module; Zava needs one scenario and has its own naming module.

## Considered options

- **Compose AVM modules** — call `avm-ptn-alz`, `avm-ptn-alz-management`, `avm-ptn-alz-connectivity-hub-and-spoke-vnet` directly, keep the accelerator's `lib/` layout
- **Copy the starter module with its templating**

## Decision outcome

Chosen option: **Compose AVM modules**.

Versions (all initialise together with the repository's exact provider pins):
`Azure/avm-ptn-alz/azurerm` 0.22.0, `Azure/avm-ptn-alz-management/azurerm` 0.10.0,
`Azure/avm-ptn-alz-connectivity-hub-and-spoke-vnet/azurerm` 0.18.1, provider `Azure/alz` 0.22.1, ALZ Library
`platform/alz` 2026.11.0 (the accelerator's pin, set in `governance/lib/alz_library_metadata.json`).
`governance/lib/` follows the accelerator: architecture definitions, archetype overrides, Zava policy
definitions, initiatives and assignments.

### Consequences

- Good: Readable code with Zava names; the same modules and library Microsoft ships.
- Bad: Upstream starter changes are adopted by hand at the monthly review (platform ADR-0024).
