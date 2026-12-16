# ADR-040: One error shape for every refusal, and no message bodies in gateway logs

- Status: Accepted (2026-11-29)
- Deciders: gateway operator (owner), Security
- Amended by: ADR-048 (2026-12-05): masked prompt and completion through the trace policy, GatewayLlmLogs off
- Amended by: ADR-050 in aiplz-platform (2026-12-07): 403 `private_access_only` on the private API; the traces and
  token metrics record the entrance
- Amended by: ADR-051 in aiplz-platform (2026-12-07): with the optional usage pipeline, one usage event per
  authenticated request (counts and metadata) to Event Hubs and the `AiplzUsage_CL` ledger
- Amended by: ADR-053 in aiplz-platform (2026-12-09): three codes in the uniform shape. 401 `subscription_key_missing`
  and 401 `subscription_key_invalid` reshape APIM's own key refusals (source `authorization`, reasons
  `SubscriptionKeyNotFound` and `SubscriptionKeyInvalid`) in `on-error`; 403 `subscription_mismatch` is the binding
  check. Diagnostics hide the `api-key` header and query parameter; usage events add `apimSubscriptionId` and
  `apimProduct`, never the key

## Context

Guide page 05 promises the same JSON body for every refusal and that no raw prompt or completion is logged (in a
hospital they may hold PHI). Policies refuse in two ways: our own `return-response` (caller not onboarded, model not allowed)
answers at once, while a failing policy (`validate-azure-ad-token`, `llm-token-limit`, `llm-content-safety`) jumps to
`on-error`, where `context.LastError` describes it in wording we do not control.

## Decision

- Body: `{"error": {"code": "<code>", "message": "<text>"}}`, `Content-Type: application/json`. Codes: 403
  `private_access_only` (the private API `/openai` from a source outside the platform's network, ADR-050), 401
  `unauthorized`, 403 `caller_not_onboarded` (also an identity onboarded for the other entrance), 403 `model_not_allowed`, 429 `token_limit` (with `Retry-After`), 403
  `token_quota`, 403 `content_blocked`, 503 `content_safety_unavailable`, 5xx `gateway_error`, and the PII step's
  (ADR-048) 400 `streaming_not_supported`, 403 `pii_blocked`, 413 `pii_check_too_large`, 503 `pii_check_unavailable`.
  The PII step answers its codes where it decides them; `aiplz-errors` maps any other failure during the step
  (stage `pii`) to 503 `pii_check_unavailable`, so it fails closed with the same body.
- Each policy that can fail is preceded by `<set-variable name="aiplz-stage" .../>`; the `aiplz-errors` fragment
  classifies by status code and stage, so it does not depend on `LastError` texts.
- Backend headers that reveal region, deployment or shared remaining capacity are stripped (`aiplz-strip-headers`).
- **Raw bodies are never logged**: the API's App Insights diagnostic logs headers only (`body_bytes = 0` in all four
  directions, never `Authorization`); token metrics carry counts only.
- **Only masked text is logged, and only through the `trace` policy** (ADR-048): the PII step writes the masked
  prompt, and the restore fragment the completion before its placeholders are restored, with source `aiplz-content`.
  The diagnostic's verbosity is `information` so those traces reach App Insights.
- **What is logged where.** `GatewayLogs` (Log Analytics, 30 days): every call, status and timing, no body. App
  Insights (30 days): requests and dependencies without bodies, the token metrics (counts per app, model, env,
  entrance) and the masked `aiplz-content` traces (Security and platform engineers, ADR-049). With the usage pipeline
  (aiplz-platform ADR-051, off in the lab): one usage event per authenticated request through Event Hubs into
  `AiplzUsage_CL` (365 days): app, model, tokens, outcome, error code, entity counts per label; never message text,
  never a personal data value, and calls refused before the token (403 `private_access_only`, 401) stay in
  `GatewayLogs` only. The event reads only the answer's `usage` block and model name.
- **APIM's LLM message logging stays off**: no `azuremonitor` diagnostic with LLM logging is created, and the
  platform's diagnostic setting sends `GatewayLogs` only, not `GatewayLlmLogs`. Microsoft does not document whether
  that log records the body before or after the policies run, so it could hold the original values the PII step
  removes.

## Consequences

- Apps and tests (T3-T6) match on `error.code`, not on prose; the usage ledger records the same codes (`ErrorCode`), so
  refusals can be counted per app and code (T13 checks a successful call's row).
- Troubleshooting uses status, stage, app and model; content only in its masked form (Security and platform
  engineers, ADR-049).
- `llm-token-limit` refusals reach `on-error` with 429 and the retry interval set (T5).
  `# verify on the first deployment`: that `llm-content-safety` refusals reach `on-error` with 403; if one answers
  directly, T6 still sees the right status, only the body differs.

## Alternatives considered

- **Citadel's alert classification from `LastError` texts**: fragile across APIM releases.
- **Logging raw bodies with masking in the log pipeline**: masking after the fact cannot recognise PHI reliably, and
  the raw body would already be stored. ADR-048 masks before the model instead and logs only that masked text.
- **GatewayLlmLogs with message logging**: convenient, but undocumented on whether it holds the masked or the original
  body.
