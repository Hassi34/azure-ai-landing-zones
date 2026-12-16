# ADR-046: Retrieval in code, snippets in the prompt, no vector store

- **Status:** Accepted
- **Date:** 2026-11-29
- **Deciders:** App team
- **Related:** data.py APP ("12 short policy snippets it ranks with embeddings"), research app-and-policies.md §B4

## Context

The assistant answers from 12 short synthetic policy snippets. It needs the most relevant ones for each question and a
way to cite them. Agent Framework could expose retrieval as a tool the model may call, or the app could retrieve first
and hand the model the result.

In one sentence: *look the answer up first, then ask the model to word it.* Like handing a colleague the right three
pages instead of the whole binder and hoping they open it.

## Decision

- At start-up the app embeds the 12 snippets (`title. text`) in **one** embeddings call through the gateway and keeps
  the vectors in memory.
- Per question: guard (ADR-043) → embed the question (one call) → rank all snippets by cosine similarity in plain Python
  (`retrieval.py`, deterministic tie-break by file order) → send the top `TOP_K` (3) inside the single user message,
  each prefixed with its id → one chat call through the Agent Framework agent, no tools.
- The answer's citations are the `[ID]`s the model wrote **that were actually provided**; anything else is dropped.

## Consequences

- Every answer costs exactly two gateway calls (one embedding, one chat): predictable tokens against the app's
  5,000 tokens-per-minute limit.
- The model cannot skip retrieval or cite a snippet it was not given.
- No vector database, no numpy: fewer services, fewer dependencies, nothing extra to secure. Ranking 12 × 1,536
  dimensions takes well under a millisecond.
- Does not scale to thousands of documents; that would call for Azure AI Search behind its own private endpoint
  (snet-pe in the landing zone is reserved for exactly this).

## Alternatives considered

- **Retrieval as an Agent Framework tool:** an extra model round trip per question, and the model may decide not to
  call it. Rejected for this size.
- **Agent Framework context provider:** idiomatic, but more machinery than a 12-item list needs. Possible later.
- **Embeddings computed at build time and baked into the image:** saves one call at start-up but ties the image to a
  model version and needs the gateway at build time, from the internet. Rejected.
