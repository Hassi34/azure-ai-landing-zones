# ADR-0184: checkov baseline and gitleaks allowlist at the repository root

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0118: checkov runs against a reviewed baseline](../../../zava-platform/docs/adr/ADR-0118-checkov-runs-against-a-reviewed-baseline.md)<br>[platform ADR-0079: High and Critical scan findings fail a PR; any secret always fails](../../../zava-platform/docs/adr/ADR-0079-high-and-critical-scan-findings-fail-a-pr-any-secret-always.md)<br>[platform ADR-0016: Exact version pins per repository](../../../zava-platform/docs/adr/ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md)<br>[ai-platform ADR-0183: Repository CI runs the gateway's own checks](ADR-0183-repository-ci-runs-the-gateway-s-own-checks-with-the-shared-.md) |

## Context and problem statement

CI scans the whole repository, gateway and agent landing zone, so checkov needs one reviewed baseline and
gitleaks one configuration. Upstream's gateway-only checkov baseline listed findings that have since been
fixed.

## Considered options

- **One reviewed baseline and one gitleaks config at the repository root** (chosen)
- **Per-folder files** — two configurations for one scan

## Decision outcome

Chosen option: **One reviewed baseline and one gitleaks config at the repository root**.

- `/.checkov.baseline` was generated with checkov 3.4.5 exactly as CI runs it: from the repository root,
  `--framework terraform --skip-path /tests/`, with `zava-platform` checked out next to it (local
  modules are followed, so findings in `../zava-platform/modules/subnet-baseline` appear with that
  path). Each finding was reviewed: all 31 are CKV_TF_1 (module source not pinned to a commit hash) on
  Terraform Registry AVM module calls (agent landing zone 10, gateway modules and stacks 19,
  subnet-baseline 2), accepted as in platform ADR-0118: registry modules are pinned to exact versions
  (`gateway/scripts/ci/check-avm-versions.sh` enforces one version per module) and can't be pinned to a
  commit. The list is in `pipelines/README.md`.
- Not in the baseline: one inline, justified `#checkov:skip=CKV_AZURE_215` in
  `gateway/stacks/gateway-config/backends.tf` (`http` is the APIM backend protocol type).
- checkov parses every file: a validation in `gateway/modules/access-contract/variables.tf` keeps its
  `||` operators at line ends, which python-hcl2 requires (same expression, same tests).
- `/.gitleaks.toml`: default rules plus one narrow allowlist for CAF resource names given as examples
  (`apim = "apim-aigw-prod-eus2-001"` in every stack's `variables.common.tf`, flagged as `generic-api-key`).

### Consequences

- Good: Any new checkov finding or secret fails CI; the accepted ones are listed and explained.
- Bad: A new finding in `zava-platform/modules/subnet-baseline` fails this repository's CI too,
  until it is fixed there or added here.
