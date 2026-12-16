# ADR-0107: Integrated vectorisation through the AI gateway with the embeddings contract key

| | |
|---|---|
| Status | Accepted — amended by [ska ADR-0120: Vectorisation off until AI Search can reach the gateway](ADR-0120-vectorisation-off-until-ai-search-can-reach-the-gateway.md) and [ska ADR-0121: custom Web API skill and vectorizer with the contract key and a gateway token](ADR-0121-embeddings-through-a-custom-web-api-skill-with-the-contract-key-and-a-gateway-token.md) |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — knowledge |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0029: How agents and AI Search reach gateway-hosted models](../../../zava-ai-platform/docs/adr/ADR-0029-how-agents-and-ai-search-reach-gateway-hosted-models.md)<br>[ai-platform ADR-0011: Subscription key plus Entra JWT with app roles](../../../zava-ai-platform/docs/adr/ADR-0011-subscription-key-plus-entra-jwt-with-app-roles-for-every-con.md)<br>[ai-platform ADR-0002: The AI gateway is the only path to models](../../../zava-ai-platform/docs/adr/ADR-0002-the-ai-gateway-is-the-only-path-to-models.md)<br>[ska ADR-0004: Tag values and contract limits](ADR-0004-tag-values-and-contract-limits-for-the-staff-knowledge-assis.md) |

## Context and problem statement

ai-platform ADR-0029 routes AI Search embeddings through the gateway. The Azure OpenAI embedding skill and vectorizer accept APIM `azure-api.net` endpoints (preview), but send either an `api-key` **or** a managed-identity token for the Cognitive Services audience — never both, and the audience cannot be changed. The `ska-search-embeddings` contract requires the key **and** a JWT with Model.Invoke for `app-aigw-<env>` (ai-platform ADR-0011), which Search cannot produce. Whether Search (Basic, multi-tenant outbound) can reach an internal-VNet APIM at all is also unverified (no shared private link to an internal APIM).

## Considered options

- **Embedding skill + vectorizer → gateway `/openai` with the contract key; contract change requested; `vectorisation: none` fallback** (chosen)
- Custom Web API skill/vectorizer with `authResourceId` (needs an APIM translation API; SharePoint ACLs are not carried through custom Web API skills)
- Search managed identity token, gateway validating the Cognitive Services audience
- Embeddings computed by the release job and pushed (no query-time vectorizer)

## Decision outcome

Chosen option: **Embedding skill + vectorizer → gateway `/openai` with the contract key; contract change requested; `vectorisation: none` fallback**.

- Skill and vectorizer: `resourceUri` = gateway, deployment and model `text-embedding-3-small`, 1,536 dimensions, `apiKey` = `ska-search-embeddings` key (`embedding.auth = api_key`). Chunks of 2,000 characters with 200 overlap; index projections, one chunk per search document.
- Hand-over: the contract needs `jwt_required = false` (key-only, model limited to embeddings, 50k TPM) — or the gateway accepts the Search identity's Cognitive Services token, in which case `embedding.auth = managed_identity` here sends no key. The Search identity's Model.Invoke assignment is then unnecessary.
- `vectorisation: none` in `knowledge/settings.json` drops the vector field, vectorizer and embedding skill (keyword + semantic ranker, no gateway calls from Search) if the network path fails in dev.
- API version `2026-08-01-preview` for every knowledge definition, because APIM endpoints are preview.

### Consequences

- Good: Native skills, no custom code to run; embeddings still metered and logged by the gateway.
- Good: A working fallback that needs no other repository.
- Bad: Needs a gateway contract change and weakens ADR-0011 for this one contract.
- Bad: Preview API for a Tier1 workload; the key is stored in the Search definitions (masked in this repo's logs).
