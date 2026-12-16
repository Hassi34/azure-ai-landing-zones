# ADR-0114: Pipeline tools installed by script at pinned versions

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |

## Context and problem statement

Terraform tasks from the Visual Studio Marketplace need an organization-level extension install; agent images ship whatever Terraform version is current.

## Considered options

- **Script install, pinned versions** (chosen)
- **Marketplace Terraform tasks**
- **Use the image's tools**

## Decision outcome

Chosen option: **Script install, pinned versions**.

`pipelines/scripts/install-tools.sh` installs Terraform (version from `.terraform-version`, SHA-256 verified against HashiCorp's checksums), tflint 0.66.0, gitleaks 8.30.1, checkov 3.4.5 (and Trivy 0.76.2 for repositories that build images). Versions live in `pipelines/tool-versions.env` and are bumped by Renovate.

### Consequences

- Good: No marketplace extension; same versions everywhere.
- Bad: A few seconds of install time per job.
