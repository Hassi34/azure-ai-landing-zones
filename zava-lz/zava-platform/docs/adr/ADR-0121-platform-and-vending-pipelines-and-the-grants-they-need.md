# ADR-0121: Platform and vending pipelines, one stage pair per Terraform root, and the grants they need

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — pipelines / bootstrap |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0113: Shared pipeline templates in zava-platform/pipelines](ADR-0113-shared-pipeline-templates-in-zava-platform-pipelines.md)<br>[platform ADR-0115: Terraform signs in with workload identity federation and ID-token refresh](ADR-0115-terraform-signs-in-with-workload-identity-federation-and-id.md)<br>[platform ADR-0116: Plan with the plan identity, apply the saved plan in a deployment job](ADR-0116-plan-with-the-plan-identity-apply-the-saved-plan-in-a-deploy.md)<br>[platform ADR-0200: Three platform roots: governance, management, connectivity](ADR-0200-three-platform-roots-governance-management-connectivity.md)<br>[platform ADR-0214: AVNM for IP address management only](ADR-0214-avnm-for-ip-address-management-only.md)<br>[platform ADR-0261: Vending reads groups and Azure DevOps with its plan identity](ADR-0261-vending-reads-groups-and-azure-devops-with-its-plan-identity.md)<br>ai-platform ADR-0101: the gateway finds its vended spoke, route table and pipeline identities |

## Context and problem statement

The platform layer has three Terraform roots that share one variable group, one identity pair and one
Azure DevOps environment per environment (ADR-0200). The stage template named its stages and plan artifact
after layer and environment only, and took a single var file, so it could run one root per layer
environment. Vending (ADR-0261), connectivity (ADR-0214) and the gateway's gateway-config stack
(ai-platform ADR-0101) each need a right nobody grants yet.

## Considered options

- **One stage pair per root, named `<layer>_<env>_<stack>`, with a var-file list** (chosen)
- **One pipeline per platform root** — five definitions instead of one for the platform, run order lost

## Decision outcome

Chosen option: **One stage pair per root**.

- `templates/stages/terraform-layer.yml` takes `stack` (stage names `plan_/apply_<layer>_<env>_<stack>`,
  artifact `plan-<layer>-<env>-<stack>`) and `varFiles` (a list, applied in order). A plan stage that depends on
  an apply stage also runs when that apply was skipped for having no changes.
- `pipelines/platform.yml`: canary governance (applies on `develop`); prod governance → management →
  connectivity (each applies on `main` after approval on `platform-prod`). `pipelines/vending.yml`: canary
  on `develop`, prod on `main`. The drift pipeline plans all seven root/environment pairs; CI validates every
  root and module.
- Bootstrap creates the `platform` and `vending` pipeline definitions, authorizes each for its own plan and
  apply service connections, variable groups and environments (drift: plan connections only), and adds both
  to the build-validation policies with path filters.
- Grants: vending plan identities get Graph `Group.Read.All` and Azure DevOps Basic access as project
  Readers (ADR-0261; with vending's two apply identities and the owner that is five Basic users, the free
  allowance); the management group contributor role gains `Microsoft.Network/register/action`, so
  connectivity registers the network provider at the AVNM management groups itself.
- The AI gateway's four vended pipeline identities get Graph `Application.Read.All` from the admin-run
  `identity/assignments` root (ADR-0112), because granting Graph app roles needs Privileged Role
  Administrator.
- Landing-zone repositories create their own pipeline definitions; Azure DevOps asks a Project
  Administrator to permit the vended service connections, variable group and environment on each
  pipeline's first run. Vending doesn't pre-authorize pipelines that don't exist yet.

### Consequences

- Good: One platform pipeline keeps the run order of the three roots, and every stage still uses only its
  layer's identities.
- Good: Every new grant is narrow and lands in the root that already holds that kind of right.
- Bad: The template's parameters changed (`varFile` → `varFiles`, new `stack`); consumers pin a
  `pipelines/vX.Y.Z` tag, so this is a new major tag before any repository consumes it.
- Bad: `Application.Read.All` lets the gateway identities read every app registration in the tenant
  (read only).
