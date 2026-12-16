# ADR-0004: Tag values and contract limits for the staff knowledge assistant

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-staff-knowledge-assistant — staff knowledge assistant |
| Decided by | Zava owner (planning session) |
| Resolves | OD-44 (open decisions in docs/architecture.md) |

## Context and problem statement

The assistant needed Owner/CostCenter values and gateway limits.

## Considered options

- **Proposed values** (chosen)
- **Defaults everywhere**
- **Numeric cost centers**

## Decision outcome

Chosen option: **Proposed values**.

- Tags: `Owner = App-ska-Owners` (group name, no personal data); `CostCenter = clinical-apps`
  (organisation codes: `platform`, `ai-platform`, `clinical-apps`).
- Gateway contracts: dev agent contract 10k TPM / 1M tokens per month; prod agent contract 20k TPM /
  2M per month; AI Search embeddings contract 50k TPM.

### Consequences

- Good: No personal data in tags; limits sized for indexing bursts.
- Bad: Prod limits are guesses until usage is observed.
