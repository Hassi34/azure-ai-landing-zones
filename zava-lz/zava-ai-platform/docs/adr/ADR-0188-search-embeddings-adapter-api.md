# ADR-0188: Search embeddings adapter API

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-26 |
| Scope | zava-ai-platform — gateway (llm-backend-onboarding stack) |
| Decided by | Claude, under the owner's standing instruction, implementing the owner's choice in ska ADR-0121 |
| Related | [ska ADR-0121: Embeddings through a custom Web API skill and vectorizer with the contract key and a gateway token](../../../zava-staff-knowledge-assistant/docs/adr/ADR-0121-embeddings-through-a-custom-web-api-skill-with-the-contract-key-and-a-gateway-token.md)<br>[ai-platform ADR-0011: Subscription key plus Entra JWT with app roles](ADR-0011-subscription-key-plus-entra-jwt-with-app-roles-for-every-con.md)<br>ai-platform ADR-0031: PII anonymisation and content safety on the LLM APIs |

## Context and problem statement

AI Search's custom Web API skill and vectorizer can send the access contract's key and a token for the gateway app,
but in Search's format (`{"values": [{"recordId", "data": {"text"}}]}` in, `data.vector` out), not the Azure OpenAI
embeddings format. The gateway's Azure OpenAI API builds its backend URL from the incoming path, so a new operation
inside it would be routed wrongly.

## Considered options

- **A separate adapter API that calls the gateway's own Azure OpenAI API** (chosen)
- **An extra operation in the Azure OpenAI API** — needs changes to its routing and to upstream's spec.
- **An Azure Function in the landing zone** — a new service to run, patch and reach privately.

## Decision outcome

Chosen option: **a separate adapter API that calls the gateway's own Azure OpenAI API**.

- `search-embeddings-adapter-api` at `/search-embeddings`, one operation
  `POST /deployments/{deployment-id}/embeddings`; backend = `<gateway_url>/openai` (this gateway, resolved privately).
- Inbound: 401 without an `api-key` header or a bearer token; 400 without records; the records become
  `{"input": [...], "dimensions": n}`; the `dimensions` query parameter is removed. The caller's `api-key` and
  `Authorization` headers go on unchanged: the Azure OpenAI API checks the contract (key, JWT, `Model.Invoke`),
  anonymises, checks content safety, applies the token limit and records usage, exactly as for any caller.
- Outbound: a 200 becomes one `{"recordId", "data": {"vector"}}` per record in order (a record without an embedding
  gets an error); errors pass through and Search marks the records failed.
- No subscription of its own (`subscription_required = false`), no diagnostics (bodies are document text), not
  attached to any product, and not listed in `api_names`.
- `search_embeddings_adapter.enabled` is false by default and is turned on together with the network entry of
  ska hand-over item 2; `allowed_source_ranges` (IPv4 CIDRs) adds an `ip-filter` when APIM sees AI Search's address
  directly.

### Consequences

- Good: every gateway check stays in one policy; the adapter only reshapes JSON.
- Bad: each embedding call passes through APIM twice (adapter, then the Azure OpenAI API).
- Bad: the forwarding of the caller's headers and the self-call are verified only at the first dev deploy.
