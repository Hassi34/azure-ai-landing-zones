# ADR-0105: Access contract rules enforced in code

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — gateway |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0011: Subscription key plus Entra JWT with app roles for every contract](ADR-0011-subscription-key-plus-entra-jwt-with-app-roles-for-every-con.md)<br>[ai-platform ADR-0031: PII anonymisation and content safety in the LLM API policies](ADR-0031-pii-anonymisation-and-content-safety-in-the-llm-api-policies.md)<br>[gateway-config ADR-0002: Small default token limits per contract](../../../zava-ai-gateway-config/docs/adr/ADR-0002-small-default-token-limits-per-contract.md)<br>[ai-platform ADR-0029: How agents and AI Search reach gateway-hosted models](ADR-0029-how-agents-and-ai-search-reach-gateway-hosted-models.md) |

## Context and problem statement

Upstream contracts default to key-only access, no token limit and allow a custom `policy_xml` that replaces the generated product policy (and with it the JWT check). Zava requires key + Entra JWT with an app role on every contract (ADR-0011) and default limits (gateway-config ADR-0002).

## Considered options

- **Validations and defaults in the access-contracts stack** (chosen)
- **Review only**

## Decision outcome

Chosen option: **Validations and defaults in the access-contracts stack**.

- Every service: `jwt_required = true` (default) and `required_roles` from `Model.Invoke`, `MCP.Invoke`,
  `Agent.Invoke` (default `["Model.Invoke"]`); tokens are validated against `app-aigw-<env>` found by name
  in gateway-config.
- `token_limit` defaults to 10,000 tokens per minute and 1,000,000 per month and can't be null.
- `policy_xml` isn't accepted.
- Contracts don't create Foundry connections (`foundry.enabled = false`): the agent landing zone owns
  the APIM connection in its own Foundry project (ai-platform ADR-0029).

### Consequences

- Good: A contract PR can't weaken authentication or drop limits.
- Good: Reviewers check business values, not policy XML.
- Bad: Tool/agent policies that need more than the properties must be added to the gateway code.
