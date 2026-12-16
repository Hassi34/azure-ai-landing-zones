# ADR-0013: Semantic cache is off

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |

## Context and problem statement

The semantic cache returns stored answers for similar prompts, partitioned by contract and model, not by user.

## Considered options

- **Off** (chosen) — no cross-user reuse, no Redis cost
- **On for non-PHI contracts**

## Decision outcome

Chosen option: **Off**.

No semantic cache and no Azure Managed Redis are deployed.

### Consequences

- Good: No cross-user answer leakage; lower cost.
- Bad: No token savings from repeated questions.
