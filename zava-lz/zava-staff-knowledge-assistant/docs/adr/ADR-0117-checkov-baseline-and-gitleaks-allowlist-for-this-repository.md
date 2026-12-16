# ADR-0117: checkov baseline and gitleaks allowlist for this repository

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — repository |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0118: checkov against a reviewed baseline](../../../zava-platform/docs/adr/ADR-0118-checkov-runs-against-a-reviewed-baseline.md) |

## Context and problem statement

CI runs checkov and gitleaks like the other repositories. checkov follows the local template into `zava-ai-platform` and `zava-platform` and flags their registry module calls; the tests use obviously fake key strings.

## Considered options

- **Reviewed `.checkov.baseline` and a narrow `.gitleaks.toml` allowlist at the repository root** (chosen)
- Skip checks globally
- No checkov on the consuming repository

## Decision outcome

Chosen option: **Reviewed `.checkov.baseline` and a narrow `.gitleaks.toml` allowlist at the repository root**.

- Baseline: 12 findings, all CKV_TF_1 (module source not pinned to a commit hash) on the template's Azure Verified Module calls and subnet-baseline — registry modules are pinned to exact versions (platform ADR-0016, ADR-0118). No finding is in `infra/` itself.
- gitleaks: default rules plus an allowlist for `test-key-not-a-secret`, `test-embeddings-key-not-a-secret`, `dry-run-placeholder` and `destroy-writes-no-connection`.
- Refresh the baseline by pull request when the template's module calls change or `infra/` switches to the git source.

### Consequences

- Good: Same practice as the platform and AI platform repositories.
- Bad: Baseline must be reviewed when the template changes.
