# ADR-0106: Synthetic corpus of twenty Markdown documents in three containers, metadata from front matter

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — knowledge |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ska ADR-0002: Synthetic Blob documents and SharePoint Online as knowledge](ADR-0002-synthetic-blob-documents-and-sharepoint-online-as-knowledge.md)<br>[ska ADR-0005: Curated synthetic evaluation dataset](ADR-0005-curated-synthetic-evaluation-dataset.md) |

## Context and problem statement

Knowledge must be synthetic, small, realistic enough to test retrieval and citations, and clearly fictional.

## Considered options

- **Twenty short Markdown documents with YAML front matter, one container per category** (chosen)
- Generated PDFs
- One large handbook
- Public hospital policies (not allowed: real content)

## Decision outcome

Chosen option: **Twenty short Markdown documents with YAML front matter, one container per category**.

- `knowledge/documents/{policies,sops,formulary}`: 8 policies, 7 SOPs, 5 formulary sections of the fictional Zava General Hospital. Each opens with a SYNTHETIC DOCUMENT banner; no real people, contacts or patients; the formulary lists availability and restrictions only, never doses.
- Front matter (`doc_id`, `title`, `category`, `department`, `version`, `effective_date`, `audience`) becomes blob metadata, which the indexer maps to index fields; titles are stored as `DOC-ID: Title` so citations name the document exactly.
- Synthetic SharePoint seed content (one all-staff and two restricted documents) is in `knowledge/sharepoint-seed` for the owner to upload.

### Consequences

- Good: Every evaluation answer can be traced to a sentence in a document.
- Good: Small enough to index for a few cents of embeddings.
- Bad: Markdown is simpler than real intranet content (no tables in PDFs, no scanned files).
