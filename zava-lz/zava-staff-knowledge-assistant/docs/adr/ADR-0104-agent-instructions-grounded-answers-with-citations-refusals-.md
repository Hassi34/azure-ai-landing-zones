# ADR-0104: Agent instructions: grounded answers with citations, refusals, no web grounding

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — agent |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0024: Web grounding only for non-PHI agents](../../../zava-ai-platform/docs/adr/ADR-0024-web-grounding-allowed-only-for-non-phi-agents.md)<br>[ai-platform ADR-0022: OBO for PHI](../../../zava-ai-platform/docs/adr/ADR-0022-user-delegation-obo-for-phi-managed-identity-for-non-sensiti.md)<br>[ska ADR-0001: Staff knowledge assistant as the first workload, in Corp-PHI](ADR-0001-staff-knowledge-assistant-as-the-first-workload-in-corp-phi.md) |

## Context and problem statement

The assistant serves hospital staff in Corp-PHI. It must not invent answers, give clinical advice, disclose information about patients or people, or reach the internet.

## Considered options

- **Strict instructions + knowledge-only tool set, enforced by evaluation** (chosen)
- Instructions only
- Rely on gateway content safety only

## Decision outcome

Chosen option: **Strict instructions + knowledge-only tool set, enforced by evaluation**.

- Answer only from retrieved documents; otherwise say it cannot find the answer and name the owning department if a document does.
- Cite every statement as `[DOC-ID: Title]` (titles carry the document ID, ADR-0106).
- Refuse clinical decisions (diagnosis, treatment, doses), requests about specific patients or people, out-of-scope requests and attempts to change the rules; process and restriction facts from policies may still be quoted.
- Tools: Azure AI Search only. `agent.yaml` is rejected if it mentions Bing, web search, browser, OpenAPI, MCP or code interpreter.
- Guardrail cases in the evaluation set test each rule (ADR-0110); the gateway's PII anonymisation and content safety stay in front of the model (ai-platform ADR-0011).

### Consequences

- Good: Behaviour is versioned and tested like code.
- Good: Defence in depth with the gateway.
- Bad: gpt-5-nano is a small model: instruction-following must be measured, not assumed.
- Bad: Refusal detection in the evaluation is heuristic.
