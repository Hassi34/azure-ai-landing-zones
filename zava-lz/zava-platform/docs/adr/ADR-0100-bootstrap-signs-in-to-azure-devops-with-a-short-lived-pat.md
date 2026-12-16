# ADR-0100: Bootstrap signs in to Azure DevOps with a short-lived PAT

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |

## Context and problem statement

Terraform's Azure DevOps provider needs credentials when bootstrap runs locally.

## Considered options

- **Short-lived PAT** (chosen)
- **Entra via Azure CLI**

## Decision outcome

Chosen option: **Short-lived PAT**.

The operator creates a personal access token (7-day expiry, minimal scopes) and exports it as `AZDO_PERSONAL_ACCESS_TOKEN`; it is never written to files or state.

### Consequences

- Good: Works with every provider version.
- Bad: A secret exists for the duration of the run; revoke it after bootstrap.
