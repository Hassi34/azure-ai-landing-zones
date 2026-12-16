# ADR-0022: User delegation (OBO) for PHI; managed identity for non-sensitive data

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Related | [ska ADR-0002: Synthetic Blob documents and SharePoint Online as knowledge](../../../zava-staff-knowledge-assistant/docs/adr/ADR-0002-synthetic-blob-documents-and-sharepoint-online-as-knowledge.md) |

## Context and problem statement

Agents can access data as the signed-in user (on-behalf-of) or as their own identity.

## Considered options

- **OBO for PHI, MI otherwise** (chosen)
- **Always OBO**
- **Service identity**

## Decision outcome

Chosen option: **OBO for PHI, MI otherwise**.

Any patient or clinical data source is accessed with user delegation, so retrieval is trimmed to what the user may see. Agents may use their managed identity for non-sensitive corpora (policies, SOPs).

### Consequences

- Good: Least-privilege retrieval for sensitive data.
- Bad: Every data source must carry permission metadata or support user tokens.
