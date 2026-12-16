# ADR-0002: Synthetic Blob documents and SharePoint Online as knowledge

| | |
|---|---|
| Status | Accepted — amended by [ska ADR-0003: SharePoint content indexed into AI Search with permissions](ADR-0003-sharepoint-content-indexed-into-ai-search-with-permissions.md) |
| Date | 2026-11-15 |
| Scope | zava-staff-knowledge-assistant — staff knowledge assistant |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0022: User delegation (OBO) for PHI; managed identity for non-sensitive data](../../../zava-ai-platform/docs/adr/ADR-0022-user-delegation-obo-for-phi-managed-identity-for-non-sensiti.md) |

## Context and problem statement

Candidate sources: Blob documents, SharePoint Online, SQL via MCP, FHIR.

## Considered options

- **Blob documents** (chosen) — synthetic policies, SOPs, formulary indexed by AI Search / Foundry IQ
- **SharePoint Online** (chosen) — Zava M365 tenant with user-level permissions
- **SQL via MCP**
- **FHIR (Synthea)**

## Decision outcome

Chosen option: **Blob documents + SharePoint Online**.

Knowledge comes from synthetic documents in Blob storage and from SharePoint Online sites in the Zava tenant, with retrieval trimmed per user.

### Consequences

- Good: Realistic hospital intranet pattern.
- Bad: SharePoint is a SaaS endpoint: needs firewall egress and identity flows; some SharePoint retrieval options carry extra licensing.

## Open follow-ups (not decided here)

- Resolved: Which SharePoint integration (indexed vs remote retrieval) and its licence requirements — OD-29. (OD-29 → [ska ADR-0003: SharePoint content indexed into AI Search with permissions](ADR-0003-sharepoint-content-indexed-into-ai-search-with-permissions.md))
