# ADR-0210: Daily cap of 1 GB on the central workspace in the lab

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0044: Central Log Analytics workspace with per-application Application Insights](ADR-0044-central-log-analytics-workspace-with-per-application-applica.md)<br>[platform ADR-0045: 90 days interactive retention, 6 years long-term for audit data](ADR-0045-90-days-interactive-retention-6-years-long-term-for-audit-da.md)<br>[platform ADR-0005: Monthly cost envelope of $300–$1,000](ADR-0005-monthly-cost-envelope-of-300-1-000.md) |

## Context and problem statement

Unbounded diagnostic settings created by policy can ingest more than the budget allows.

## Considered options

- **1 GB/day cap + alert** (chosen)
- **No cap**

## Decision outcome

Chosen option: **1 GB/day cap + alert**.

Lab profile: `daily_quota_gb = 1` (at most ~USD 70/month ingestion) with an hourly alert when the cap is hit. Production profile: no cap (`-1`).

### Consequences

- Good: Predictable worst-case cost.
- Bad: Logs stop for the rest of the day when the cap is reached — an audit gap the alert makes visible.
