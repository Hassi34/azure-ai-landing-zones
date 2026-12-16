# ADR-0031: PII anonymisation and content safety in the LLM API policies

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Resolves | OD-28 (open decisions in docs/architecture.md) |
| Amends | [ai-platform ADR-0009: Always anonymise PHI before it reaches a model](ADR-0009-always-anonymise-phi-before-it-reaches-a-model.md)<br>[ai-platform ADR-0012: Content safety on every contract](ADR-0012-content-safety-on-every-contract.md) |

## Context and problem statement

Upstream applies both only through a contract's custom policy XML.

## Considered options

- **API-level policy** (chosen)
- **Contract properties, default on**
- **Global APIM policy**

## Decision outcome

Chosen option: **API-level policy**.

Both fragments are added to the LLM API policies (Universal LLM and Azure OpenAI-compatible APIs), so every product inherits them and no contract can skip them.

### Consequences

- Good: Enforcement can't be bypassed by a contract.
- Bad: The fork diverges further from upstream policy files.
