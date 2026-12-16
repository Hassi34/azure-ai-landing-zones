# ADR-0160: Separate storage accounts for Agent Service files and knowledge documents

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | ai-platform ADR-0018: retrieval stack<br>ska ADR-0002: synthetic Blob documents |

## Context and problem statement

Agent Service needs BYO storage for agent files (possibly user uploads); the retrieval stack needs a document store that AI Search indexes.

## Considered options

- **Two accounts; Search reaches documents through a resource instance rule** (chosen)
- **One shared account**
- **Two accounts with a Search shared private link**

## Decision outcome

Chosen option: **Two accounts; Search reaches documents through a resource instance rule**.

`stagent…` holds Agent Service containers; `st…docs…` holds the knowledge containers (`documents_containers`).
Both: Standard LRS, shared keys off, public access off, blob private endpoint. AI Search indexers reach the
document account through a resource instance rule for the Search service plus its managed identity (trusted
service) instead of a billed shared private link.

### Consequences

- Good: Project identities cannot write the knowledge corpus; no shared-private-link cost.
- Bad: One more private endpoint (~$7.30/month).
