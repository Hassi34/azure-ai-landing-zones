# ADR-0119: Synthetic-content rules enforced by tests

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — repository |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ska ADR-0002: Synthetic Blob documents and SharePoint Online as knowledge](ADR-0002-synthetic-blob-documents-and-sharepoint-online-as-knowledge.md)<br>[ska ADR-0005: Curated synthetic evaluation dataset](ADR-0005-curated-synthetic-evaluation-dataset.md) |

## Context and problem statement

All documents and evaluation data must be synthetic (ska ADR-0002, ADR-0005; programme rule). Mistakes are easy when writing realistic hospital content.

## Considered options

- **Unit tests enforce the rules on every commit** (chosen)
- Review only

## Decision outcome

Chosen option: **Unit tests enforce the rules on every commit**.

- Every corpus document opens with the SYNTHETIC DOCUMENT banner and names the hospital as fictional; extensions are marked fictional; no e-mail addresses or 10-digit phone numbers; formulary sections contain no dose-like strings; metadata is ASCII.
- Evaluation rows reference only corpus documents and carry an honest review status (*owner review pending*) until the owner reviews them.

### Consequences

- Good: Cheap guard against real-looking data slipping in.
- Bad: Pattern checks cannot prove the absence of every kind of real data; the owner's review remains needed.
