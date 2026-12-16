# ADR-0016: Showback of AI consumption

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0005: Usage pipeline on Logic App Workflow Standard with a policy exemption](ADR-0005-usage-pipeline-on-logic-app-workflow-standard-with-a-policy.md) |

## Context and problem statement

Usage can be shown per contract/cost center or charged back.

## Considered options

- **Showback** (chosen) — Cosmos DB usage data + Power BI report
- **Chargeback**

## Decision outcome

Chosen option: **Showback**.

Usage per contract and cost center is reported (Cosmos DB usage database, Power BI). No internal billing.

### Consequences

- Good: Visibility without billing processes.
- Bad: Power BI report setup is manual.
