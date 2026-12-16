# ADR-0103: How the LLM API policies anonymise PII and run content safety

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — gateway |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0009: Always anonymise PHI before it reaches a model](ADR-0009-always-anonymise-phi-before-it-reaches-a-model.md)<br>[ai-platform ADR-0012: Content safety on every contract](ADR-0012-content-safety-on-every-contract.md)<br>[ai-platform ADR-0031: PII anonymisation and content safety in the LLM API policies](ADR-0031-pii-anonymisation-and-content-safety-in-the-llm-api-policies.md)<br>[ai-platform ADR-0029: How agents and AI Search reach gateway-hosted models](ADR-0029-how-agents-and-ai-search-reach-gateway-hosted-models.md) |

## Context and problem statement

ADR-0031 puts PII anonymisation and content safety into the Universal LLM and Azure OpenAI-compatible API policies. Upstream offers both only as contract-level snippets (pii-anonymization / pii-deanonymization fragments, `llm-content-safety`), has three more LLM APIs (Unified AI, AI Model Inference, Realtime) and lets a feature flag remove the fragments.

## Considered options

- **Gateway-owned fragments included by both LLM API policies** (chosen) — settings in gateway-config, fail closed
- **Per-contract snippets** — upstream; a contract could omit them

## Decision outcome

Chosen option: **Gateway-owned fragments included by both LLM API policies**.

- gateway-config deploys two more shared fragments: `llm-safety-settings` (anonymise, audit,
  confidence 0.8, no excluded categories, language en, fail closed: the PII service being down returns
  502) and `content-safety` (`llm-content-safety` on the four harm categories, FourSeverityLevels,
  threshold 4 = medium and high like the Azure OpenAI default filter, Prompt Shields on, completions
  checked). Values come from `llm_safety`; `features.pii_redaction`, `pii_anonymization` and
  `content_safety` can no longer be false.
- Both LLM API policies, after model access and before routing: settings → `pii-anonymization` on JSON
  POST bodies (`set-body` with the placeholders) → `content-safety` on the anonymised body. A POST that
  isn't JSON is rejected with 415 (it can't be anonymised). Outbound: `pii-deanonymization` when entities
  were replaced, then the `pii-audit` event (counts per category, no PII).
- llm-backend-onboarding refuses to plan without these fragments and rejects the Unified AI, AI Model
  Inference and Realtime APIs, which don't carry the steps.

### Consequences

- Good: Every contract, and every Foundry or AI Search caller, gets the same protection; contracts can't change it.
- Good: Content Safety never sees original PHI.
- Bad: Streamed answers are buffered for de-anonymisation (the client gets them at once).
- Bad: Embedding inputs are anonymised too, so vectors are computed on placeholders.
- Bad: Each request costs a Language PII call and a Content Safety call.
