# ADR-0057: Add IaC, secret and image scanning to CI

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0079: High and Critical scan findings fail a PR; any secret always fails](ADR-0079-high-and-critical-scan-findings-fail-a-pr-any-secret-always.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-16 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0018: PR quality gates: lint, validate, test, drift and delete guard](ADR-0018-pr-quality-gates-lint-validate-test-drift-and-delete-guard.md) |

## Context and problem statement

Security scanning was not selected as a gate, but the registry decision assumed image scanning.

## Considered options

- **IaC + secrets + images** (chosen) — checkov, gitleaks, Trivy
- **Images only**
- **None**

## Decision outcome

Chosen option: **IaC + secrets + images**.

PR pipelines add checkov (Terraform), gitleaks (secrets) and Trivy (container images, before push to ACR). Findings above an agreed severity fail the PR; accepted findings go in a baseline file.

### Consequences

- Good: Misconfigurations, leaked secrets and vulnerable images are caught before merge.
- Bad: Baseline/suppression files must be maintained.

## Open follow-ups (not decided here)

- Resolved: Severity threshold that fails a PR — OD-35. (OD-35 → [platform ADR-0079: High and Critical scan findings fail a PR; any secret always fails](ADR-0079-high-and-critical-scan-findings-fail-a-pr-any-secret-always.md))
