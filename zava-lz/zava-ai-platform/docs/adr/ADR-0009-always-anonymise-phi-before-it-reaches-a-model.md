# ADR-0009: Always anonymise PHI before it reaches a model

| | |
|---|---|
| Status | Accepted — amended by [ai-platform ADR-0031: PII anonymisation and content safety in the LLM API policies](ADR-0031-pii-anonymisation-and-content-safety-in-the-llm-api-policies.md) |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0010: Keep anonymised prompt, response and tool-call traces for 30 days](ADR-0010-keep-anonymised-prompt-response-and-tool-call-traces-for-30.md)<br>[ai-platform ADR-0012: Content safety on every contract](ADR-0012-content-safety-on-every-contract.md) |

## Context and problem statement

The gateway can block, anonymise or allow PII/PHI per request using Azure AI Language PII detection.

## Considered options

- **Anonymize always** (chosen) — replace PHI with placeholders before the model and restore it in the response, for every contract
- **Per contract**
- **Block always**
- **Allow always**

## Decision outcome

Chosen option: **Anonymize always**.

Every LLM request through the gateway passes PII/PHI anonymisation (placeholders such as `<Person_0>`) before reaching the model; responses are de-anonymised before returning to the caller. This applies to all contracts.

### Consequences

- Good: Models never receive identifiable patient data.
- Bad: Added latency and Language service cost per request; placeholders can reduce answer quality.
- Bad: Upstream applies PII handling only through a custom per-contract `policy_xml`, so the fork must apply it to every contract.

## Open follow-ups (not decided here)

- Resolved: How the fork enforces it for all contracts (API-level policy vs generated product policy) — OD-28. (OD-28 → [ai-platform ADR-0031: PII anonymisation and content safety in the LLM API policies](ADR-0031-pii-anonymisation-and-content-safety-in-the-llm-api-policies.md))
