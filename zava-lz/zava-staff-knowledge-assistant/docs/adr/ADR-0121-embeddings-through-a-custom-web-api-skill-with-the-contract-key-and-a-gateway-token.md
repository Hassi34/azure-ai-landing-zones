# ADR-0121: Embeddings through a custom Web API skill and vectorizer with the contract key and a gateway token

| | |
|---|---|
| Status | Accepted (network entry awaiting Security-Ops approval) |
| Date | 2026-11-26 |
| Scope | zava-staff-knowledge-assistant — knowledge |
| Decided by | Zava owner (2026-11-26), on Claude's recommendation |
| Amends | [ska ADR-0107: Integrated vectorisation through the AI gateway](ADR-0107-integrated-vectorisation-through-the-ai-gateway-with-the-emb.md)<br>[ska ADR-0120: Vectorisation off until AI Search can reach the gateway](ADR-0120-vectorisation-off-until-ai-search-can-reach-the-gateway.md) |
| Related | [ai-platform ADR-0188: Search embeddings adapter API](../../../zava-ai-platform/docs/adr/ADR-0188-search-embeddings-adapter-api.md)<br>[ai-platform ADR-0011: Subscription key plus Entra JWT with app roles](../../../zava-ai-platform/docs/adr/ADR-0011-subscription-key-plus-entra-jwt-with-app-roles-for-every-con.md) |

## Context and problem statement

Every access contract requires the subscription key **and** a token with `Model.Invoke` for the gateway app
(ai-platform ADR-0011), and that requirement stays. AI Search's native Azure OpenAI embedding skill and vectorizer
send an API key **or** a managed-identity token for the Cognitive Services audience, never both ("configure only
one authentication method"), so every embedding call gets 401 (ska ADR-0107, ADR-0120).

Checked on 2026-11-26:

- Microsoft's Agent Landing Zone (Azure/agent-landing-zone) does not route Search's embeddings through a gateway:
  Search calls the Foundry account directly with its identity over a shared private link.
- Microsoft's AI gateway landing zone (Azure/terraform-ai-gateway-landing-zone) supports key + token per contract
  with a configurable token audience, but has no AI Search pattern.
- Search's **custom Web API** skill and vectorizer have `httpHeaders` (any header, e.g. `api-key`) and
  `authResourceId` (a managed-identity token for an application we name, `api://<appId>`). They are the only Search
  features that can carry both credentials. They speak Search's own `values/recordId/data` format.
- Search's shared private link to API Management supports **APIM Premium v2 only**, for **indexer** enrichments only;
  Microsoft states it doesn't apply to query-time vectorization. Every staff question needs a query-time embedding,
  so Search must reach the gateway over a public route whatever the APIM tier.

## Considered options

- **Custom Web API skill + vectorizer → a gateway adapter API, key + token** (chosen)
- **Key-only embeddings contract** — native skill, `jwt_required = false`; weakens a PHI contract.
- **Search's own token, no key** — native skill with managed identity; the gateway accepts the Cognitive Services
  audience and checks the caller's object ID; drops the key, so the contract (limits, usage) must key on identity.
- **Pipeline-pushed embeddings + our own search tool** — fully private, key + token kept, but replaces Foundry's
  built-in Azure AI Search tool and, later, the SharePoint indexer's permission trimming.
- **Direct private link from Search to the Foundry account** (the Agent Landing Zone's pattern) — private and
  cheap, but embeddings bypass the gateway (no contract, PII anonymisation or usage records).

## Decision outcome

Chosen option: **Custom Web API skill + vectorizer → a gateway adapter API, key + token**, provided Security-Ops
accepts one narrowly exposed entry (below).

- `knowledge/settings.json` `embedding.auth = "custom_web_api"`. `render.to_custom_web_api` turns the Blob index's
  embedding skill into a `#Microsoft.Skills.Custom.WebApiSkill` and its vectorizer into a `customWebApi` vectorizer:
  - `uri` = `<gateway>/search-embeddings/deployments/text-embedding-3-small/embeddings?api-version=2024-10-21&dimensions=1536`
    (the adapter of ai-platform ADR-0188);
  - `httpHeaders` = `{"api-key": <ska-search-embeddings key>}` (from the pipeline, masked in dry runs and logs);
  - `authResourceId` = `release_settings.ai_gateway_audience` (`api://<client id of app-aigw-<env>>`), so Search's
    system identity sends a token for the gateway app;
  - skill `batchSize` 16 and `degreeOfParallelism` 2 (within the contract's 50k tokens a minute); output `vector`.
- The contract is unchanged: key + JWT + `Model.Invoke`. The AI Search identity gets `Model.Invoke` on
  `app-aigw-<env>` (zava-platform/identity/assignments, from `principals_for_gateway_app_roles.search`).
- The adapter forwards both credentials to the gateway's Azure OpenAI API, so the contract checks, PII
  anonymisation, content safety, token limits and usage events run there as for any caller.
- SharePoint: Microsoft lists the custom Web API skill as **not supported with SharePoint ACL ingestion**, so the
  permission-trimmed `ska-sharepoint` index stays keyword + semantic in this mode (it is off by default, ADR-0109).
- Network: AI Search needs one entry that reaches the adapter only: allowed from AI Search's outbound ranges
  (`AzureCognitiveSearch` service tag), every request still checked for key and token. How (for example an
  Application Gateway publishing only `/search-embeddings`, or APIM exposure limited to that path) is the platform's
  decision and needs Security-Ops approval (hand-over item 2). APIM Premium v2 with a shared private link would
  cover indexing only, so it is not needed for this design.
- `vectorisation` stays `none` (ADR-0120) until that entry exists; then one setting switches vectors on.

### Consequences

- Good: no contract is weakened; Foundry's built-in Azure AI Search tool keeps working; one place (the gateway's
  Azure OpenAI API) enforces every check.
- Good: no APIM Premium v2; the adapter is a policy, not a new service.
- Bad: one internet-reachable path for AI Search (key + token + source filter), which Security-Ops must accept.
- Bad: Microsoft documents `httpHeaders` and `authResourceId` as independent properties but shows no example using
  both; the first dev run must confirm Search sends both.
- Bad: the SharePoint index has no vectors while it uses ACL ingestion.
