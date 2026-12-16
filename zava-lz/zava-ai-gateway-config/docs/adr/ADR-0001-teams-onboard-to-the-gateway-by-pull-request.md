# ADR-0001: Teams onboard to the gateway by pull request

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-gateway-config — access contracts |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0015: Environment values: in-repo for platform, separate repo for the gateway](../../../zava-platform/docs/adr/ADR-0015-environment-values-in-repo-for-platform-separate-repo-for-th.md)<br>[gateway-config ADR-0002: Small default token limits per contract](ADR-0002-small-default-token-limits-per-contract.md) |

## Context and problem statement

Access contracts define a team's products, allowed models, quotas and keys.

## Considered options

- **PR to config repo** (chosen)
- **Request to AI platform team**

## Decision outcome

Chosen option: **PR to config repo**.

An app team opens a PR adding `access-contracts/<use-case>.tfvars` in `ai-gateway-config`. `AI-Platform-Ops` reviews and approves; the pipeline applies it (one Terraform state per contract).

### Consequences

- Good: Self-service with review; full history per contract.
- Bad: App teams must learn the contract schema.
