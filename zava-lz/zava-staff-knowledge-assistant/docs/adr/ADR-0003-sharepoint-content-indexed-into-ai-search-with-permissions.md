# ADR-0003: SharePoint content indexed into AI Search with permissions

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-staff-knowledge-assistant — staff knowledge assistant |
| Decided by | Zava owner (planning session) |
| Resolves | OD-29 (open decisions in docs/architecture.md) |
| Amends | [ska ADR-0002: Synthetic Blob documents and SharePoint Online as knowledge](ADR-0002-synthetic-blob-documents-and-sharepoint-online-as-knowledge.md) |

## Context and problem statement

Live SharePoint retrieval through the Microsoft 365 Copilot path generally needs Copilot licences per user (to verify).

## Considered options

- **Indexed into AI Search** (chosen)
- **Live retrieval / SharePoint tool**
- **Copy to Blob**

## Decision outcome

Chosen option: **Indexed into AI Search**.

SharePoint content is indexed by Foundry IQ / AI Search together with its permissions, so retrieval is trimmed per user. The indexer uses an app registration with Graph read rights (created by the identity stack).

### Consequences

- Good: No Copilot licences; per-user trimming kept.
- Bad: Index freshness depends on the indexer schedule; Graph read rights are broad.
