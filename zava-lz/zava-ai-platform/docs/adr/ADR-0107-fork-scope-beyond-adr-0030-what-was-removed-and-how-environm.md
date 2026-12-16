# ADR-0107: Fork scope beyond ADR-0030: what was removed and how environments are run

| | |
|---|---|
| Status | Accepted — amended by [ai-platform ADR-0183: Repository CI runs the gateway's own checks with the shared install step](ADR-0183-repository-ci-runs-the-gateway-s-own-checks-with-the-shared-.md) |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — gateway |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0030: Fork keeps network, app-hosting, platform, gateway-config, llm-backend-onboarding, access-contracts](ADR-0030-fork-keeps-network-app-hosting-platform-gateway-config-llm-b.md)<br>[platform ADR-0016: Exact version pins per repository with automated upgrade PRs](../../../zava-platform/docs/adr/ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md)<br>[platform ADR-0117: Pipeline settings in variable groups; environment values committed per layer](../../../zava-platform/docs/adr/ADR-0117-pipeline-settings-in-variable-groups-environment-values-comm.md)<br>[platform ADR-0012: One Terraform state storage account per layer](../../../zava-platform/docs/adr/ADR-0012-one-terraform-state-storage-account-per-layer.md) |

## Context and problem statement

ADR-0030 removes the bootstrap and identity stacks. Upstream also ships GitHub workflows, scenario `examples/`, a local `environments/` folder, an Entra app module and script, and provider ranges.

## Considered options

- **Remove what other layers own; keep reference material** (chosen)
- **Keep everything**

## Decision outcome

Chosen option: **Remove what other layers own; keep reference material**.

- Removed: `.github/` (Azure DevOps pipelines live in `zava-platform/pipelines`), `examples/` and
  `environments/` (values are in `zava-ai-gateway-config`), `modules/gateway-entra-app` and
  `scripts/entra_id_setup.py` (the gateway app belongs to `zava-platform/identity`).
- Kept: `docs/` (marked as upstream reference, links to removed folders point to upstream at
  `74bddfd`), the validation notebooks and Python tools (they read the config repository), the Taskfile
  for local runs, `logicapp-src/`.
- Exact provider pins (azurerm 4.81.0, azapi 2.13.0, azuread 3.10.0, random 3.9.1, time 0.14.2,
  modtm 0.4.0, archive 2.8.1, null 3.3.2), Terraform `~> 1.14`, `.terraform-version` 1.16.5, lock files
  for linux_amd64, darwin_arm64, darwin_amd64, windows_amd64; `backend "azurerm" {}` configured by the
  pipeline; AVM telemetry off.
- State: one container per environment in vending's state account; keys `<stack>.tfstate` and
  `access-contracts/<use-case>.tfstate`.
- `tests/examples.tftest.hcl` of each stack plans the committed values of the config repository
  (`scripts/ci/check-config.sh`).

### Consequences

- Good: One owner per concern; the fork stays close to upstream elsewhere.
- Bad: Upstream docs mention removed commands (`task bootstrap`, GitHub workflows); the gateway README lists the differences.
