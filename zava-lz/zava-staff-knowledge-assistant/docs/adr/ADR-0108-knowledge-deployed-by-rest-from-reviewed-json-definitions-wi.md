# ADR-0108: Knowledge deployed by REST from reviewed JSON definitions, with change-only upload

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — knowledge |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0160: Separate storage for agent files and knowledge](../../../zava-ai-platform/docs/adr/ADR-0160-separate-storage-accounts-for-agent-service-files-and-knowle.md)<br>[ska ADR-0002: Synthetic Blob documents and SharePoint Online as knowledge](ADR-0002-synthetic-blob-documents-and-sharepoint-online-as-knowledge.md) |

## Context and problem statement

Index, data sources, skillset and indexers must be created or updated by the pipeline; the corpus upload should not re-embed unchanged documents; removed documents must leave the index.

## Considered options

- **JSON definitions with `${PLACEHOLDERS}`, applied by `ska_knowledge.deploy` over REST with Entra auth** (chosen)
- azure-search-documents SDK objects in code
- Terraform (no data-plane resources for Search objects in azurerm)
- Portal import wizard

## Decision outcome

Chosen option: **JSON definitions with `${PLACEHOLDERS}`, applied by `ska_knowledge.deploy` over REST with Entra auth**.

- `knowledge/search/{blob,sharepoint}/*.json` are reviewed definitions; the renderer fills names, gateway endpoint and key, and orders index → data sources → skillset → indexers.
- Upload compares content MD5 and metadata, so only changed documents are re-embedded. Documents removed from the repository get `is_deleted=true`, which each data source's soft-delete policy turns into index deletions.
- One data source and one indexer per container, all into `ska-knowledge`; no schedule (the corpus changes only through the pipeline). After applying, the Blob indexers run and a keyword count plus a vector query (which exercises the gateway vectorizer) must find `POL-001`.
- `--dry-run` renders everything with the key redacted (used by CI); `--recreate-index` is refused in prod.

### Consequences

- Good: Definitions are diffable; preview features usable; idempotent.
- Good: Cheap: unchanged documents cost nothing.
- Bad: Breaking index changes need `--recreate-index` (dev) or a new index name (prod).
- Bad: Hand-written REST client to maintain.
