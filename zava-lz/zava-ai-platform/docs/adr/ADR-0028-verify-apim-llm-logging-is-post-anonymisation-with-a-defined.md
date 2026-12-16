# ADR-0028: Verify APIM LLM logging is post-anonymisation, with a defined fallback

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Resolves | OD-11 (open decisions in docs/architecture.md) |

## Context and problem statement

Microsoft docs don't state whether built-in LLM logs capture the prompt before or after policy transformation.

## Considered options

- **Test, with fallback** (chosen)
- **Always custom logging**
- **Built-in, accept risk**

## Decision outcome

Chosen option: **Test, with fallback**.

In dev, send synthetic PII and inspect `ApiManagementGatewayLlmLog`. If original values appear, built-in message logging is turned off and the anonymised body is logged by policy after the anonymisation step (to the AI trace workspace via Event Hub or App Insights). The test becomes a regression check.

### Consequences

- Good: Uses the built-in table if it is safe.
- Bad: The result is unknown until the dev gateway exists.
