# ADR-0010: Keep anonymised prompt, response and tool-call traces for 30 days

| | |
|---|---|
| Status | Accepted — amended by [ai-platform ADR-0027: AI trace workspace per environment in the gateway subscriptions](ADR-0027-ai-trace-workspace-per-environment-in-the-gateway-subscripti.md) |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0009: Always anonymise PHI before it reaches a model](ADR-0009-always-anonymise-phi-before-it-reaches-a-model.md)<br>[platform ADR-0044: Central Log Analytics workspace with per-application Application Insights](../../../zava-platform/docs/adr/ADR-0044-central-log-analytics-workspace-with-per-application-applica.md) |

## Context and problem statement

The owner wants end-to-end observability: input/output prompts and tool calls. The upstream default
logs only metadata. Content traces must not become a PHI store.

## Considered options

- **Keep content traces** (chosen) — prompts, completions and tool calls
- **Anonymized only** (chosen) — store what the model saw, never the original PHI
- **Dedicated AI trace workspace** (chosen) — separate Log Analytics + App Insights with narrow RBAC
- **All four layers** (chosen) — gateway LLM logs, agent OpenTelemetry, MCP/A2A via APIM, evaluation runs
- **30 days** (chosen) — content retention; 6-year audit stays metadata-only
- **Metadata only**

## Decision outcome

Chosen option: **Keep content traces + Anonymized only + Dedicated AI trace workspace + All four layers + 30 days**.

- Captured: APIM LLM logs (prompts/completions/tokens), agent OpenTelemetry traces with gen_ai content
  (model, tool and agent spans), request/response logging on MCP and A2A APIs, and evaluation runs.
- Content is stored only in anonymised form.
- Stored in a dedicated AI trace workspace (Log Analytics + Application Insights), readable by
  `AI-Platform-Ops` and `Auditors` only.
- Content retention 30 days. The 6-year audit trail remains metadata-only.

### Consequences

- Good: Full debugging and evaluation of agent behaviour.
- Bad: Must prove that every layer logs post-anonymisation content; agent traces may include retrieved document text.

## Open follow-ups (not decided here)

- Resolved: Verify APIM LLM logging records the anonymised (not original) prompt — OD-11. (OD-11 → [ai-platform ADR-0028: Verify APIM LLM logging is post-anonymisation, with a defined fallback](ADR-0028-verify-apim-llm-logging-is-post-anonymisation-with-a-defined.md))
- Resolved: Which subscription hosts the trace workspace and how per-app App Insights relate to it — OD-10. (OD-10 → [ai-platform ADR-0027: AI trace workspace per environment in the gateway subscriptions](ADR-0027-ai-trace-workspace-per-environment-in-the-gateway-subscripti.md))
