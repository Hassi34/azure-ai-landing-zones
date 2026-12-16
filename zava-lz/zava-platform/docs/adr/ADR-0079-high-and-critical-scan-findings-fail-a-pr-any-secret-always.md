# ADR-0079: High and Critical scan findings fail a PR; any secret always fails

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0118: checkov runs against a reviewed baseline](ADR-0118-checkov-runs-against-a-reviewed-baseline.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-35 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0057: Add IaC, secret and image scanning to CI](ADR-0057-add-iac-secret-and-image-scanning-to-ci.md) |

## Context and problem statement

checkov, gitleaks and Trivy needed a failure threshold.

## Considered options

- **High + Critical** (chosen)
- **Critical only**
- **Medium and above**

## Decision outcome

Chosen option: **High + Critical**.

checkov and Trivy findings of High or Critical severity fail the PR; lower severities are reported only. Any gitleaks finding fails the PR. Accepted findings go into a reviewed baseline file.

### Consequences

- Good: Blocks serious issues without drowning PRs in noise.
- Bad: Medium findings can accumulate unnoticed unless reviewed.
