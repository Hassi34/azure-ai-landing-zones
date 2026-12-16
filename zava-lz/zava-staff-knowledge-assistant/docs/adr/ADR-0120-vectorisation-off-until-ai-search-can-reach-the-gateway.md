# ADR-0120: Vectorisation off until AI Search can reach the gateway

| | |
|---|---|
| Status | Accepted (amended) |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — knowledge |
| Decided by | Zava owner (OD-51), on Claude's recommendation |
| Amends | [ska ADR-0107: Integrated vectorisation through the AI gateway](ADR-0107-integrated-vectorisation-through-the-ai-gateway-with-the-emb.md) |
| Amended by | [ska ADR-0121: custom Web API skill and vectorizer with the contract key and a gateway token](ADR-0121-embeddings-through-a-custom-web-api-skill-with-the-contract-key-and-a-gateway-token.md) — vectors stay off until AI Search has a network entry to the gateway |

## Context and problem statement

Integrated vectorisation sends AI Search's embedding calls to the gateway. Two things block it in the lab:
AI Search calls from Microsoft's network, which can't reach the dev APIM in internal VNet mode; and the
embedding skill sends a key **or** a token, never both, while every contract requires both (ai-platform
ADR-0011). Either fix is an owner decision: a key-only embeddings contract plus a reachable endpoint, a
private-endpoint-capable APIM, or a direct private link from Search to the Foundry account.

## Decision outcome

The owner chose to keep vectors off for now (OD-51, 2026-11-16): `knowledge/settings.json` sets
`vectorisation: none` (keyword + semantic ranker). The gateway path stays implemented and is switched back on with
one setting once AI Search can reach a gateway it may call.

Options considered and set aside for now:

- **Private link from AI Search to the gateway's Foundry account** — about $7 a month, real vectors, but
  embeddings (including users' queries) would bypass the gateway's PII anonymisation and contracts.
- **A private-endpoint-capable APIM** plus a Search shared private link to it — keeps everything behind the
  gateway but costs roughly $650 a month more in dev.

### Consequences

- Good: the first dev release works without weakening a contract or adding cost.
- Bad: no vector search; answers rely on keyword + semantic ranking.
