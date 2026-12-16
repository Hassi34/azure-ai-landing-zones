# ADR-0018: PR quality gates: lint, validate, test, drift and delete guard

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0057: Add IaC, secret and image scanning to CI](ADR-0057-add-iac-secret-and-image-scanning-to-ci.md), [platform ADR-0131: Delete guard protects the AI services that hold state](ADR-0131-delete-guard-protects-the-ai-services-that-hold-state.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |

## Context and problem statement

Checks every repository's pipelines enforce.

## Considered options

- **Lint + validate + test** (chosen) — fmt, validate, tflint, `terraform test` with mocked providers
- **Drift + delete guard** (chosen) — nightly plan raises a work item on drift; PR fails if a plan deletes protected resource types
- **Security scans** — checkov, gitleaks
- **Docs + conventions** — terraform-docs, pre-commit, conventional commits

## Decision outcome

Chosen option: **Lint + validate + test + Drift + delete guard**.

Every repository's PR pipeline runs `terraform fmt -check`, `terraform validate`, `tflint` and
`terraform test` (mocked). A nightly pipeline plans every stack and raises an Azure Boards work item on
drift. Plans that delete protected resource types fail the PR.

### Consequences

- Good: Fast, deterministic checks; drift visibility.
- Bad: No static security scanning or secret scanning in CI.

## Open follow-ups (not decided here)

- Resolved: Whether any security or image scanning runs in CI (the ACR decision mentions scanning) — OD-16. (OD-16 → [platform ADR-0057: Add IaC, secret and image scanning to CI](ADR-0057-add-iac-secret-and-image-scanning-to-ci.md))
