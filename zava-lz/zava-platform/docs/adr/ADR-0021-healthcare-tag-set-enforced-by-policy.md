# ADR-0021: Healthcare tag set, enforced by policy

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0020: CAF naming with a short suffix only where uniqueness requires](ADR-0020-caf-naming-with-a-short-suffix-only-where-uniqueness-require.md) |

## Context and problem statement

Mandatory tags for cost, ownership, data classification and compliance scope.

## Considered options

- **Healthcare set** (chosen) — Owner, CostCenter, Environment, Application, DataClassification, Criticality, ComplianceScope, ManagedBy
- **Minimal set** — Owner, Environment, CostCenter, Application

## Decision outcome

Chosen option: **Healthcare set**.

Mandatory tags: `Owner`, `CostCenter`, `Environment`, `Application`, `DataClassification`
(Public / Internal / Confidential / PHI), `Criticality` (Tier0–Tier3), `ComplianceScope` (e.g. HIPAA),
`ManagedBy` (the repository). Azure Policy denies subscriptions and resource groups without them and
inherits them onto resources (Modify).

### Consequences

- Good: Classification is machine-readable for policy and reporting.
- Bad: Every module must pass tags through; Deny effects can block early deployments.
