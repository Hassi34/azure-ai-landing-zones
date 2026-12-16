# ADR-0031: Assign the HIPAA HITRUST initiative for audit at the intermediate root

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0003: Mimic a US hospital under HIPAA / HITRUST](ADR-0003-mimic-a-us-hospital-under-hipaa-hitrust.md)<br>[platform ADR-0030: Assign the policy baseline in audit mode first, then enforce](ADR-0030-assign-the-policy-baseline-in-audit-mode-first-then-enforce.md) |

## Context and problem statement

Regulatory compliance initiatives give a mapped control view in Defender for Cloud.

## Considered options

- **HIPAA HITRUST** (chosen) — built-in initiative, audit
- **NIST SP 800-53 R5**
- **MCSB (default)**
- **ISO 27001**

## Decision outcome

Chosen option: **HIPAA HITRUST**.

The built-in HIPAA HITRUST initiative is assigned at `zava` with audit effects.

### Consequences

- Good: Compliance dashboard aligned to the chosen regime.
- Bad: Audit only; some controls need parameters (e.g. application names, storage prefixes) to be meaningful.
