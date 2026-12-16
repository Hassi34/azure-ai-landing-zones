# ADR-0004: Synthetic data only, with controls built as if PHI were present

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0003: Mimic a US hospital under HIPAA / HITRUST](ADR-0003-mimic-a-us-hospital-under-hipaa-hitrust.md) |

## Context and problem statement

Zava is a personal environment. Real patient data must not be put at risk, but the controls
must still be realistic enough to carry into the hospital.

## Considered options

- **Synthetic only** (chosen) — never real PHI; all controls designed and enforced as if it were PHI
- **Real data later** — controls must be audit-ready for real data

## Decision outcome

Chosen option: **Synthetic only**.

Only synthetic data enters Zava (synthetic policies, SOPs, formulary documents, synthetic notes).
Data is still classified (`DataClassification = PHI` where the data would be PHI at the hospital) and
the PHI controls (anonymisation, private networking, logging restrictions) are enforced on it.

### Consequences

- Good: No real compliance exposure; controls are still exercised end to end.
- Bad: Some behaviours (PII detection quality on real notes) can't be validated with synthetic data.
