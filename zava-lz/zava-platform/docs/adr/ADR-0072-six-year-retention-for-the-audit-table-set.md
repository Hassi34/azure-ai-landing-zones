# ADR-0072: Six-year retention for the audit table set

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-18 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0045: 90 days interactive retention, 6 years long-term for audit data](ADR-0045-90-days-interactive-retention-6-years-long-term-for-audit-da.md) |

## Context and problem statement

Which tables count as the audit trail.

## Considered options

- **Audit set** (chosen)
- **Minimal set**
- **Everything**

## Decision outcome

Chosen option: **Audit set**.

6-year long-term retention applies to: AzureActivity, Entra AuditLogs, Key Vault audit events, APIM gateway logs (metadata), gateway usage events and Azure Firewall logs. Other tables keep 90 days.

### Consequences

- Good: Covers control-plane, secret access, AI access and network evidence.
- Bad: Sign-in logs are not available on Entra ID Free.
