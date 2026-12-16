# ADR-0012: Content safety on every contract

| | |
|---|---|
| Status | Accepted — amended by [ai-platform ADR-0031: PII anonymisation and content safety in the LLM API policies](ADR-0031-pii-anonymisation-and-content-safety-in-the-llm-api-policies.md) |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0009: Always anonymise PHI before it reaches a model](ADR-0009-always-anonymise-phi-before-it-reaches-a-model.md) |

## Context and problem statement

Prompt shields (jailbreak/prompt injection) and harmful-content filtering can run at the gateway, or rely on deployment content filters only.

## Considered options

- **All contracts** (chosen) — Azure AI Content Safety on every LLM product plus Foundry content filters
- **Foundry filters only**

## Decision outcome

Chosen option: **All contracts**.

Azure AI Content Safety checks run at the gateway for every LLM product, in addition to the content filters on each Foundry model deployment.

### Consequences

- Good: Defence in depth against prompt injection and harmful content.
- Bad: Extra latency and cost; upstream exposes content safety only via custom `policy_xml`, so the fork must apply it globally.
