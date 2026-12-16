# ADR-0100: Infra root instantiates the agent landing zone template, one state per environment

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — infra |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0150: Template consumed by prefixed tag](../../../zava-ai-platform/docs/adr/ADR-0150-agent-landing-zone-template-is-a-terraform-module-consumed-b.md)<br>[platform ADR-0080: Layers find each other by deterministic names](../../../zava-platform/docs/adr/ADR-0080-layers-find-each-other-by-deterministic-names-and-data-looku.md)<br>[platform ADR-0085: Vending creates state, identities and service connections](../../../zava-platform/docs/adr/ADR-0085-vending-creates-each-landing-zone-s-state-identities-and-ser.md)<br>[platform ADR-0089: Modules referenced by git source with semver tag](../../../zava-platform/docs/adr/ADR-0089-modules-referenced-by-azure-repos-git-source-with-semver-tag.md)<br>[platform ADR-0090: Five repositories by owner and release cadence](../../../zava-platform/docs/adr/ADR-0090-consolidate-into-five-repositories-by-owner-and-release-cade.md)<br>[platform ADR-0016: Exact version pins per repository](../../../zava-platform/docs/adr/ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md) |

## Context and problem statement

The assistant's landing zone is an instance of `zava-ai-platform/agent-landing-zone`. The template is not tagged yet (its repository is not a git repository), vending already created the subscription, spoke, state account and pipeline identities, and dev and prod must be deployable separately.

## Considered options

- **`infra/` root calling the template by relative path, later by prefixed git tag; one state per environment** (chosen)
- Copy the template into this repository
- One root with both environments (for_each over dev and prod)
- Workspaces per environment in one state container

## Decision outcome

Chosen option: **`infra/` root calling the template by relative path, later by prefixed git tag; one state per environment**.

- `infra/main.tf` calls `../../zava-ai-platform/agent-landing-zone` and `../../zava-platform/modules/naming`; the comment there gives the git source (`?ref=agent-landing-zone/vX.Y.Z`) that replaces it once the template is tagged. Pipelines check the repositories out side by side, as on a laptop.
- State: the vended account and container `<env>`, key `infra.tfstate`; backend values come from `vg-ska-<env>`.
- `environments/<env>/infra.tfvars` hold only the gateway endpoint, audience and models; the spoke, route table and apply identity are found by their vended names. Placeholders (`xxxx`, all-zero GUID) fail validation, so a plan cannot run against a half-configured gateway.
- Settings from the template's `examples/ska`: tags `PHI`/`HIPAA`/`App-ska-Owners`/`clinical-apps`, `application = staff-knowledge-assistant` (as in the vending definition), criticality Tier2 (dev) / Tier1 (prod), project `assistant`, containers `policies`, `sops`, `formulary`, no Bing, Container Apps off, App Configuration Developer (dev) / Standard (prod), Key Vault retention 7 / 90 days.
- Providers pinned exactly (azapi 2.13.0, azurerm 4.81.0, modtm 0.4.0, random 3.9.1, time 0.14.2) with a lock file for linux_amd64, darwin_arm64, darwin_amd64 and windows_amd64; `azuread` is not needed here.

### Consequences

- Good: Same layout and rules as every other root; dev and prod plans are independent.
- Good: Swapping to the tagged template is a one-line change.
- Bad: Until the template is tagged, a template change reaches this landing zone at its next plan (the pipeline checks out `zava-ai-platform` main).
- Bad: checkov flags the template's registry module calls (CKV_TF_1, baselined — ADR-0117).
