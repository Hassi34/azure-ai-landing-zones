# ADR-0002: Small default token limits per contract

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-gateway-config — access contracts |
| Decided by | Zava owner (planning session) |
| Related | [gateway-config ADR-0001: Teams onboard to the gateway by pull request](ADR-0001-teams-onboard-to-the-gateway-by-pull-request.md) |

## Context and problem statement

Contracts can start unlimited or with a default limit.

## Considered options

- **Small default** (chosen) — e.g. 10k tokens/minute and 1M tokens/month, raised via PR with justification
- **No default limit**

## Decision outcome

Chosen option: **Small default**.

New contracts start at 10,000 tokens per minute and 1,000,000 tokens per month unless the PR justifies more.

### Consequences

- Good: Runaway cost and noisy neighbours are contained.
- Bad: Teams hit limits early and must raise PRs.
