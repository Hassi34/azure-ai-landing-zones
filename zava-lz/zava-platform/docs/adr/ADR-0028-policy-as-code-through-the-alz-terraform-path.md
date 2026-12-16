# ADR-0028: Policy as code through the ALZ Terraform path

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0027: Build the platform with the ALZ IaC Accelerator (Terraform, AVM)](ADR-0027-build-the-platform-with-the-alz-iac-accelerator-terraform-av.md)<br>[platform ADR-0030: Assign the policy baseline in audit mode first, then enforce](ADR-0030-assign-the-policy-baseline-in-audit-mode-first-then-enforce.md) |

## Context and problem statement

Azure Policy can be managed through the ALZ Terraform modules and library, through EPAC, or custom Terraform.

## Considered options

- **ALZ Terraform path** (chosen) — `avm-ptn-alz` + `Azure/alz` provider + ALZ Library archetypes with overrides
- **EPAC** — Enterprise Policy as Code (PowerShell)

## Decision outcome

Chosen option: **ALZ Terraform path**.

Policy definitions, initiatives and assignments come from the ALZ Library archetypes via `avm-ptn-alz`.
Zava changes (extra archetypes for `ai-platform` and `corp-phi`, parameter values, enforcement
mode, custom DNS policies) are expressed as archetype overrides and additional assignments in this
repository, not by editing library JSON.

### Consequences

- Good: One toolchain (Terraform) for everything.
- Bad: EPAC skills, common in regulated organisations, aren't practised here.
