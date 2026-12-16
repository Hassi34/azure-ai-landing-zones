# ADR-0005: Usage pipeline on Logic App Workflow Standard with a policy exemption

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0032: Resolve policy conflicts with narrow exemptions managed as code](../../../zava-platform/docs/adr/ADR-0032-resolve-policy-conflicts-with-narrow-exemptions-managed-as-c.md)<br>[ai-platform ADR-0016: Showback of AI consumption](ADR-0016-showback-of-ai-consumption.md) |

## Context and problem statement

The usage pipeline (Event Hub → Logic App → Cosmos DB) can run keyless on an App Service Environment v3
(2–4 h to create, always-on cost) or on Workflow Standard, which needs storage shared-key access
(blocked by ALZ `Deny-Storage-Shared-Key`).

## Considered options

- **Workflow Standard + exemption** (chosen) — Logic App Standard with private endpoint; time-boxed exemption as code
- **Disable in lab**
- **ASE v3 keyless**

## Decision outcome

Chosen option: **Workflow Standard + exemption**.

The usage-ingestion Logic App runs on a Workflow Standard plan behind a private endpoint with public access off. Its storage account has a time-boxed `Deny-Storage-Shared-Key` exemption. ASE v3 (keyless) is the documented hospital design.

### Consequences

- Good: Fast to create; usage reporting works in the lab.
- Bad: Shared-key storage in a regulated design (mitigated by private endpoint and exemption expiry).

## Lab and production profiles

Lab: Workflow Standard + exemption. Production: ASE v3 keyless, no exemption.

## Open follow-ups (not decided here)

- Resolved: Exemption expiry period — OD-26. (OD-26 → [platform ADR-0075: Time-boxed exemptions expire after 90 days](../../../zava-platform/docs/adr/ADR-0075-time-boxed-exemptions-expire-after-90-days.md))
