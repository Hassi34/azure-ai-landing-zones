# ADR-0102: CI checks the values against the gateway code they deploy with

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-gateway-config — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [gateway-config ADR-0001: Teams onboard to the gateway by pull request](ADR-0001-teams-onboard-to-the-gateway-by-pull-request.md)<br>[gateway-config ADR-0100: Layout of the environment values and contract files](ADR-0100-layout-of-the-environment-values-and-contract-files.md)<br>[platform ADR-0056: GitFlow branches map to environments](../../../zava-platform/docs/adr/ADR-0056-gitflow-branches-map-to-environments-develop-dev-main-prod.md)<br>[ai-platform ADR-0182: Gateway pipelines check out three repositories side by side](../../../zava-ai-platform/docs/adr/ADR-0182-gateway-pipelines-check-out-three-repositories-side-by-side.md)<br>[ai-platform ADR-0183: Repository CI runs the gateway's own checks](../../../zava-ai-platform/docs/adr/ADR-0183-repository-ci-runs-the-gateway-s-own-checks-with-the-shared-.md) |

## Context and problem statement

App teams onboard by pull request to this repository (ADR-0001). Without a CI of its own, a contract with a
wrong value is found only when the gateway pipeline plans it after the merge. The gateway already has the
check: `zava-ai-platform/gateway/scripts/ci/check-config.sh` plans every committed value file against
its stack with mocked providers. Values on `develop` deploy with the gateway code on `develop`, values on
`main` with the code on `main`.

## Considered options

- **CI here runs check-config against the gateway code of the target branch** (chosen)
- **Check against both gateway branches every time** — twice the time; a value that only `develop` code
  accepts would fail a `develop` PR for no reason
- **Rely on the gateway pipeline's validate stage** — after the merge, too late for review

## Decision outcome

Chosen option: **CI here runs check-config against the gateway code of the target branch**.

- `pipelines/ci.yml` runs on pushes to `develop` and `main` and as PR build validation. It checks out this
  repository, `zava-ai-platform` and `zava-platform` side by side (ai-platform ADR-0182).
- Two jobs with run-time conditions; exactly one runs: against `zava-ai-platform` **main** for `main`,
  `release/*`, `hotfix/*` and PRs into `main` (`System.PullRequest.TargetBranch`); against its **develop**
  otherwise.
- Steps: `terraform fmt -check -recursive` (the `.tfvars` files), gitleaks over the history, `terraform init
  -backend=false` in every gateway stack, then `check-config.sh dev prod` with `CONFIG_DIR` set to this
  checkout.
- Wiring (bootstrap or an admin, nothing here calls Azure DevOps): a pipeline definition
  `zava-ai-gateway-config-ci` on `pipelines/ci.yml` with default branch `main`, permitted to read
  `zava-ai-platform` and `zava-platform`, and blocking build-validation policies on `develop` and
  `main` next to the reviewer policies of ADR-0001 and ADR-0003 (README).

### Consequences

- Good: A broken or rule-breaking contract fails its own PR, before AI-Platform-Ops review it.
- Good: The check is the gateway's own; no copy of it here.
- Bad: A value that needs a gateway change still on `develop` fails a PR into `main` until that change is
  released.
