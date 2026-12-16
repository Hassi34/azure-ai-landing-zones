# ADR-0005: Curated synthetic evaluation dataset

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-staff-knowledge-assistant — staff knowledge assistant |
| Decided by | Zava owner (planning session) |

## Context and problem statement

Pre-deploy and continuous evaluations need a dataset (part of OD-44).

## Considered options

- **Curated synthetic set** (chosen)
- **Generated only**
- **Small hand-written set**

## Decision outcome

Chosen option: **Curated synthetic set**.

About 50 question/answer pairs generated from the synthetic documents and reviewed by the owner, plus about 10 out-of-scope / should-refuse and permission-trimming cases. Versioned in the workload repository.

### Consequences

- Good: Covers grounding quality, refusals and per-user trimming.
- Bad: Must be updated when the document set changes.
