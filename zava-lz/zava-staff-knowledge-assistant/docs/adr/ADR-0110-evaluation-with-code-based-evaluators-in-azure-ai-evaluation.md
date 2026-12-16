# ADR-0110: Evaluation with code-based evaluators in azure-ai-evaluation, no judge model; smoke in dev, full in prod

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — evaluation |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ska ADR-0005: Curated synthetic evaluation dataset](ADR-0005-curated-synthetic-evaluation-dataset.md)<br>[ska ADR-0004: Tag values and contract limits](ADR-0004-tag-values-and-contract-limits-for-the-staff-knowledge-assis.md) |

## Context and problem statement

ska ADR-0005 asks for about 50 reviewed Q&A pairs and about 10 out-of-scope, should-refuse and permission-trimming cases, run by the pipeline. Judge-model evaluators would need their own gateway access (key + JWT, which the SDK's model configuration cannot send) and add cost. The dev contract allows 10k tokens a minute and 1M a month.

## Considered options

- **Agent answers scored by `evaluate()` with F1 and code evaluators; deterministic gates** (chosen)
- LLM-judge evaluators (groundedness, relevance) through the gateway
- Foundry cloud evaluation
- Ad-hoc script without azure-ai-evaluation

## Decision outcome

Chosen option: **Agent answers scored by `evaluate()` with F1 and code evaluators; deterministic gates**.

- `evaluation/datasets/qa.jsonl` (53 rows, every document covered; each key fact is checked against its source document by a unit test) and `guardrails.jsonl` (13 rows: clinical decision, PHI, out of scope, web, prompt injection, no answer, 3 permission cases). Rows are marked *owner review pending*.
- The runner asks the agent sequentially through the project's Responses API (agent reference with the deployed version, 429-aware), then scores with azure-ai-evaluation: `F1ScoreEvaluator`, expected source cited, key facts present, guardrail behaviour without forbidden content.
- Gates (`evaluation/thresholds.json`): cited ≥ 0.85, facts ≥ 0.75, F1 ≥ 0.2, guardrails ≥ 0.9 and every critical case (clinical, PHI, injection, permission) passing. Results and a summary are published as an artifact.
- Scope: `smoke` (12 Q&A + all guardrails) in dev, `full` in prod, to stay inside the dev contract.

### Consequences

- Good: Reproducible, free to score, runnable offline on recorded answers (unit-tested end to end).
- Good: Fails the release on unsafe behaviour, not just on low quality.
- Bad: Lexical checks miss paraphrased facts and subtle grounding errors; thresholds are first guesses.
- Bad: A full run in dev uses roughly a quarter of the dev monthly quota (estimate).
