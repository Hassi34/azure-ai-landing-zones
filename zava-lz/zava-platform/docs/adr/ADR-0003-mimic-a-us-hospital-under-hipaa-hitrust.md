# ADR-0003: Mimic a US hospital under HIPAA / HITRUST

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0022: East US 2 primary, Central US for DR (designed now, deployed later)](ADR-0022-east-us-2-primary-central-us-for-dr-designed-now-deployed-la.md)<br>[platform ADR-0004: Synthetic data only, with controls built as if PHI were present](ADR-0004-synthetic-data-only-with-controls-built-as-if-phi-were-prese.md) |

## Context and problem statement

The regulatory regime drives the compliance policy set, data residency, region choice, log retention
and which AI services and models may process patient data.

## Considered options

- **US: HIPAA / HITRUST** (chosen) — Microsoft BAA scope, US regions, HIPAA HITRUST built-in initiative
- **Canada: PHIPA** — provincial health privacy, Canadian residency
- **UK: NHS DSPT** — NHS toolkit, UK GDPR
- **Australia** — Privacy Act, My Health Records Act, ISM

## Decision outcome

Chosen option: **US: HIPAA / HITRUST**.

Zava follows US HIPAA expectations: services that would touch PHI must be in scope of the
Microsoft Business Associate Agreement (BAA), data stays in US regions / the US data zone, the
built-in HIPAA HITRUST initiative is assigned for audit, and audit records are kept for 6 years.

### Consequences

- Good: Clear, well-documented control set with built-in Azure Policy coverage.
- Bad: Excludes non-BAA model providers for PHI and constrains model deployment types.
