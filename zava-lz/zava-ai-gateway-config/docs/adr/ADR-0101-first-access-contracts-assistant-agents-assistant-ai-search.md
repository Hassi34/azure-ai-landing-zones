# ADR-0101: First access contracts: assistant agents, assistant AI Search, portal backend

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-gateway-config — access contracts |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [gateway-config ADR-0002: Small default token limits per contract](ADR-0002-small-default-token-limits-per-contract.md)<br>[gateway-config ADR-0003: PHI contracts need AI-Platform-Ops and Security-Ops approval](ADR-0003-phi-contracts-need-ai-platform-ops-and-security-ops-approval.md)<br>[ai-platform ADR-0029: How agents and AI Search reach gateway-hosted models](../../../zava-ai-platform/docs/adr/ADR-0029-how-agents-and-ai-search-reach-gateway-hosted-models.md)<br>[ai-platform ADR-0105: Access contract rules enforced in code](../../../zava-ai-platform/docs/adr/ADR-0105-access-contract-rules-enforced-in-code.md) |

## Context and problem statement

ska ADR-0004 sets the assistant's limits; the portal calls agents through the gateway (portal ADR-0006).

## Considered options

- **Three contracts per environment** (chosen)
- **One contract for the assistant**

## Decision outcome

Chosen option: **Three contracts per environment**.

- `ska-assistant`: Universal LLM + Azure OpenAI APIs, `gpt-5-nano`, dev 10k TPM / 1M a month, prod
  20k TPM / 2M a month, `Model.Invoke`, usage events on.
- `ska-search-embeddings`: Azure OpenAI-compatible API only, `text-embedding-3-small`, 50k TPM, the
  default 1M a month, `Model.Invoke` (AI Search managed identity), usage events on.
- `portal-backend.tfvars.example`: an agent (A2A) contract with `Agent.Invoke` and 60 calls/minute,
  100k a month, applied once the assistant's agent API is published in APIM.
- The assistant contracts are PHI: their PRs need AI-Platform-Ops and Security-Ops (gateway-config ADR-0003).

### Consequences

- Good: Separate keys and limits for chat and indexing; showback per contract.
- Bad: The portal contract isn't live until an agent API exists.
