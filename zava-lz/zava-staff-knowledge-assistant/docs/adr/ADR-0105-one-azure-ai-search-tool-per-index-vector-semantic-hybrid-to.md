# ADR-0105: One Azure AI Search tool per index, vector-semantic hybrid, top 5, on Basic with the free semantic plan

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — knowledge |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0156: Cheapest private-capable SKUs](../../../zava-ai-platform/docs/adr/ADR-0156-cheapest-private-capable-skus-and-expected-cost-of-an-agent.md)<br>[ska ADR-0002: Synthetic Blob documents and SharePoint Online as knowledge](ADR-0002-synthetic-blob-documents-and-sharepoint-online-as-knowledge.md) |

## Context and problem statement

The agent retrieves from AI Search through the template's project connection (Entra auth). Retrieval quality, cost and the one-index-per-tool limit of the Azure AI Search tool shape the choice.

## Considered options

- **`vector_semantic_hybrid`, top_k 5, one tool per index, Basic with the free semantic ranker plan** (chosen)
- Simple keyword search
- Foundry IQ knowledge base (agentic retrieval)
- Standard tier

## Decision outcome

Chosen option: **`vector_semantic_hybrid`, top_k 5, one tool per index, Basic with the free semantic ranker plan**.

- Blob knowledge index `ska-knowledge`: `vector_semantic_hybrid`, `top_k` 5. The SharePoint index (when enabled) is a second tool with `top_k` 3.
- Search stays Basic, one replica, one partition; the semantic ranker's free plan (1,000 queries a month) covers a lab and the evaluation set.
- Without vectorisation (ADR-0107 fallback) vector query types become `semantic`.

### Consequences

- Good: Best general-purpose relevance at no extra fixed cost.
- Good: Simple to reason about and to evaluate.
- Bad: Free semantic plan can run out with heavy use; then queries fall back to plain hybrid ranking.
- Bad: Two Search tools on one agent are unverified; a Foundry IQ knowledge base spanning both indexes is the alternative.
