# ADR-0211: Entra audit log export is created by an administrator

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0064: Accept no sign-in logs in the audit trail on Entra ID Free](ADR-0064-accept-no-sign-in-logs-in-the-audit-trail-on-entra-id-free.md)<br>[platform ADR-0072: Six-year retention for the audit table set](ADR-0072-six-year-retention-for-the-audit-table-set.md) |

## Context and problem statement

Exporting Entra AuditLogs needs a tenant diagnostic setting, which requires an Entra role (Security Administrator) the pipeline identity doesn't have.

## Considered options

- **Administrator creates it; Terraform can take over**
- **Grant the pipeline an Entra role**

## Decision outcome

Chosen option: **Administrator creates it; Terraform can take over**.

An administrator creates the tenant diagnostic setting once (runbook in `platform/README.md`). `enable_entra_audit_export` (management, default false) lets Terraform manage it instead, only if the platform apply identity is ever given the Entra role; while false, Terraform leaves the hand-made setting alone.

### Consequences

- Good: No standing Entra role for a pipeline.
- Bad: A manual step; until it is done AuditLogs aren't in the workspace.
