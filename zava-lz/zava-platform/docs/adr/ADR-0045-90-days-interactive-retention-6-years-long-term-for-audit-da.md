# ADR-0045: 90 days interactive retention, 6 years long-term for audit data

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0072: Six-year retention for the audit table set](ADR-0072-six-year-retention-for-the-audit-table-set.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0044: Central Log Analytics workspace with per-application Application Insights](ADR-0044-central-log-analytics-workspace-with-per-application-applica.md) |

## Context and problem statement

HIPAA expects audit documentation kept 6 years.

## Considered options

- **90d + 6y long-term** (chosen) — LAW long-term retention to 6 years for audit tables
- **90d + immutable export**
- **30d lab only**

## Decision outcome

Chosen option: **90d + 6y long-term**.

The central workspace keeps 90 days of interactive retention. Audit tables are kept 6 years in Log Analytics long-term retention.

### Consequences

- Good: Meets the 6-year expectation without a second store.
- Bad: Long-term data isn't tamper-evident (WORM) the way immutable storage would be.

## Open follow-ups (not decided here)

- Resolved: Which tables count as audit tables — OD-18. (OD-18 → [platform ADR-0072: Six-year retention for the audit table set](ADR-0072-six-year-retention-for-the-audit-table-set.md))
