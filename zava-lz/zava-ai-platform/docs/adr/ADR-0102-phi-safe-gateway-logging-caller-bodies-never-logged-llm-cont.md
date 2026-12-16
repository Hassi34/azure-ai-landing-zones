# ADR-0102: PHI-safe gateway logging: caller bodies never logged, LLM content only in the AI trace workspace

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — gateway |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0010: Keep anonymised prompt, response and tool-call traces for 30 days](ADR-0010-keep-anonymised-prompt-response-and-tool-call-traces-for-30.md)<br>[ai-platform ADR-0027: AI trace workspace per environment in the gateway subscriptions](ADR-0027-ai-trace-workspace-per-environment-in-the-gateway-subscripti.md)<br>[ai-platform ADR-0028: Verify APIM LLM logging is post-anonymisation, with a defined fallback](ADR-0028-verify-apim-llm-logging-is-post-anonymisation-with-a-defined.md)<br>[platform ADR-0072: Six-year retention for the audit table set](../../../zava-platform/docs/adr/ADR-0072-six-year-retention-for-the-audit-table-set.md) |

## Context and problem statement

Upstream logs request and response bodies (8 KB) of the caller and the backend to Application Insights at service level, logs full LLM messages (`largeLanguageModel messages = all`) on the LLM APIs, and sends APIM's AllLogs to its workspace. In Zava the caller's prompt and the de-anonymised answer hold PHI, while what passes the backend is anonymised (ai-platform ADR-0009). Upstream's own guidance warns that the built-in LLM log records the prompt as received. The workspace the platform stack creates is the environment's AI trace workspace (30 days, ai-platform ADR-0027); resource logs reach the central workspace by policy.

## Considered options

- **Backend bodies only, LLM messages behind a switch** (chosen) — dev proves ADR-0028, prod waits for the result
- **Upstream defaults** — caller bodies and full LLM messages everywhere
- **No content at all** — loses the traces ai-platform ADR-0010 asks for

## Decision outcome

Chosen option: **Backend bodies only, LLM messages behind a switch**.

- Caller (frontend) request and response bodies are never logged: `apim_logging.frontend_body_bytes = 0`
  at service level and on every LLM API. Backend bodies — the anonymised request and the model's answer
  before de-anonymisation — are logged to Application Insights (workspace-based, in the AI trace
  workspace) up to 8 KB: the ADR-0028 fallback is on from the start.
- `llm-backend-onboarding` `llm_logging.messages`: dev `all` (the ADR-0028 test with synthetic PII),
  prod `none` until that test has passed.
- APIM's diagnostic setting to the AI trace workspace carries only `GatewayLlmLogs`
  (`monitoring.apim_log_categories`); `GatewayLogs` etc. go to the central workspace by Azure Policy
  (6-year retention, platform ADR-0072). Cosmos DB, Event Hub, Foundry and Logic App diagnostics are left
  to policy (`policy_managed_diagnostics`).
- The AI trace workspace keeps 30 days (`monitoring.retention_in_days`).

### Consequences

- Good: No original PHI in any gateway log the fork controls.
- Good: Anonymised prompts and answers are traceable from day one.
- Bad: The platform's APIM diagnostic policy must not send `GatewayLlmLogs` to the central workspace (a category list, not allLogs) — a platform change.
- Bad: Prod has no built-in LLM message log until the dev test is done.
