# ADR-049: Tracing by default, masked content in the central workspace

- Status: Accepted (2026-12-05)
- Repository: aiplz-platform (`modules/agent-landing-zone`, `modules/apim-gateway`); consumers: every agent repository
- Builds on: ADR-031 (app telemetry goes to the platform App Insights), aiplz-gateway-config ADR-048 (PII/PHI
  anonymisation at the gateway) and ADR-040 (no raw bodies in logs)
- Amended by: ADR-050 (2026-12-07): the contract covers the landing zone's containers; a landing zone's optional
  Foundry project is not connected to App Insights (Foundry's server-side traces hold message content in clear text),
  so its prompt agents' record is the gateway's masked traces (`entrance=foundry`)

## Context

The platform wants to see what agents do: which agent called which model, how long each step took, what was asked
and what came back. Without a contract each app decides for itself whether to send telemetry, and no prompt or completion may be
logged, because in a hospital they may hold patient data. The gateway masks personal data before the model
(ADR-048), so a masked prompt and completion can be logged without the values.

The core fact: **every agent is traced, into one workspace, and the only message text in it is the gateway's masked
copy.** Like a hospital's corridor cameras: they cover every ward by default, they record who went where and when,
and they never record what is on the patient's chart.

```
agent container ─ OpenTelemetry (no message content) ─┐
   │  request span, agent and tool spans, gateway call │
   │  traceparent ──► APIM ─ request telemetry ─────────┼──► appi-aiplz-<env>-eus2 ──► log-aiplz-<env>-eus2
   │                   └─ trace aiplz-content ──────────┘    (workspace-based)          30 days; Security and
   │                      "[[PERSON_1]], MRN [[MRN_1]]"                                 platform engineers
```

## Decision

- **The template owns the telemetry contract.** `modules/agent-landing-zone` takes the platform App Insights
  (`application_insights`: ID and connection string, required), grants the app identity Monitoring Metrics Publisher
  on it (App Insights keeps local authentication off) and outputs `telemetry_env`, the environment every container
  must set:

  | Variable | Value |
  |---|---|
  | `APPLICATIONINSIGHTS_CONNECTION_STRING` | the platform App Insights `appi-aiplz-<env>-eus2` |
  | `ENABLE_INSTRUMENTATION` | `true` (Agent Framework spans) |
  | `ENABLE_SENSITIVE_DATA` | `false` (no message content in the app's own spans) |
  | `OTEL_RESOURCE_ATTRIBUTES` | `deployment.environment=<env>,service.namespace=agent-<code>` |

  `OTEL_SERVICE_NAME` stays with each container. The output is sensitive (the connection string comes from a
  sensitive provider attribute); a `dynamic "env"` block takes it as it is. Agent repositories consume it for the app
  and for the smoke job and write no telemetry variables by hand.
- **Content only from the gateway, masked.** Inside the app the text is the unmasked original, so the app keeps
  message content off in its spans (and its code forces it off even if the variable said otherwise). The gateway
  writes the masked prompt and completion with the `trace` policy (source `aiplz-content`, ADR-048); its diagnostic
  runs at verbosity `information` with W3C correlation.
- **One transaction.** The app's HTTP client (httpx2, under the openai SDK) is instrumented by
  azure-monitor-opentelemetry, so every gateway call carries a W3C `traceparent`; APIM correlates with W3C. App
  Insights shows the app's request, its agent and tool spans, the gateway call and the gateway's masked traces under
  one operation ID. The smoke test's T11 sends its own `traceparent`, and `scripts/t11_pii_logs.py` reads that
  operation's traces back.
- **No LLM message logging.** The gateway's diagnostic setting sends `GatewayLogs` only, not `GatewayLlmLogs`:
  Microsoft does not document whether that log holds the body before or after the policies run.
- **Who reads it.** App Insights is workspace-based, so everything lands in `log-aiplz-<env>-eus2` in
  `rg-aiplz-mon-<env>-eus2`, kept 30 days. Security (Reader on the subscription, Log Analytics Reader on the monitoring
  resource groups) and platform engineers (Reader on the subscription) can query it. FinOps (Cost Management Reader
  only), gateway operators (Reader on the gateway resource group only) and app teams (Reader on their own resource
  groups only) have no read on the monitoring resource group.

## Consequences

- Good: a new agent landing zone is traced from its first deployment; nobody can forget it, and no team writes its
  own telemetry wiring.
- Good: Security and platform engineers see prompts and answers, masked, next to latency, errors and token metrics.
- Bad: each chat call adds two traces of up to 30,000 characters to ingestion (Log Analytics is billed per GB); a
  busy agent should set `log_content: false` in its onboarding file to keep sizes and counts only.
- Bad: what the detector misses (ADR-048) reaches the traces; the access limits and 30-day retention are the
  backstop.
- Caveat: pipeline identities with Reader on the monitoring resource group or the subscription (the agent plan and
  apply identities, which look App Insights up; the platform plan and gateway-config identities) can technically
  query the traces too. They run reviewed pipeline code only; the production alternative below closes the gap.
- The module has a required input: each agent repository looks the platform App Insights up by name and passes it;
  the role assignment belongs to the module, not to the app's own code.

## Alternatives considered

- **Each app wires its own telemetry** (the app repository grants the role and sets the variables): works until an
  app forgets, and every team copies the same code.
- **Message content in the app's spans** (`ENABLE_SENSITIVE_DATA=true`): the app holds the unmasked text, so its spans
  would carry patient data.
- **APIM's LLM message logging** (`GatewayLlmLogs`): undocumented on whether it records masked or original bodies.
- **App telemetry in each landing zone's own workspace** (as its console logs, ADR-031): the platform would lose the
  single view across agents and the end-to-end transaction with the gateway.

## Production alternative

Content traces in a dedicated table or workspace with table-level RBAC (Security only), pipeline identities given
custom roles that read App Insights' properties but cannot query data, ingestion and query through an Azure Monitor
Private Link Scope, and data collection rules that drop or sample content traces per app.

## Related

ADR-030 (pipeline identity rights) · ADR-031 · aiplz-gateway-config ADR-040 and ADR-048 · guide pages 07, 10 and 13.
