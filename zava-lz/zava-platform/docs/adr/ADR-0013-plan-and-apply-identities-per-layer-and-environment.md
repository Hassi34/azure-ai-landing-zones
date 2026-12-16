# ADR-0013: Plan and apply identities per layer and environment

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0012: One Terraform state storage account per layer](ADR-0012-one-terraform-state-storage-account-per-layer.md)<br>[platform ADR-0026: Bootstrap owns state, pipeline identities and build agents for every layer](ADR-0026-bootstrap-owns-state-pipeline-identities-and-build-agents-fo.md) |

## Context and problem statement

Pipelines authenticate to Azure without secrets using workload identity federation. One identity can
both plan and apply, or plan and apply can be split.

## Considered options

- **Plan + apply pair** (chosen) — read-only plan identity for PR plans; scoped apply identity behind an approval gate
- **One per layer** — single identity does both

## Decision outcome

Chosen option: **Plan + apply pair**.

Each layer and environment has two user-assigned managed identities, each behind its own Azure DevOps
service connection using workload identity federation: **plan** (Reader + state Blob Data Reader) and
**apply** (only the rights its layer needs + state Blob Data Contributor). Apply runs only after an
environment approval.

### Consequences

- Good: PR plans can't change anything; no secrets anywhere.
- Bad: Twice the identities, service connections and role assignments.
