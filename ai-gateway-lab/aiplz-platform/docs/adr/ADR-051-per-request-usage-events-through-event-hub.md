# ADR-051: Per-request usage events through Event Hub (optional)

- Status: Accepted (2026-12-07)
- Repository: aiplz-platform (`modules/usage-pipeline`, `functions/usage-ledger`, stacks `network`, `monitoring`,
  `gateway`, `scripts/deploy_usage_ledger.py`, `scripts/t13_usage_events.py`, bootstrap's role allow-list);
  aiplz-gateway-config (`policies/usage-event.xml.tftpl`, fragment `aiplz-usage-event`, stacks `apis` and
  `onboarding`); agent-staff-assistant (T1 sends a traceparent)
- Builds on: ADR-013 (lab compromises), ADR-017 (showback), ADR-033 (deploy only what changed), ADR-049 (tracing),
  aiplz-gateway-config ADR-040 and ADR-048
- Amends: ADR-017 (a ledger next to the token metrics), ADR-030 (the rights it needs), aiplz-gateway-config ADR-040
  (what is logged where)
- Amended by: ADR-053 (2026-12-09): two fields, `apimSubscriptionId` and `apimProduct` (columns `ApimSubscriptionId`,
  `ApimProduct`): the subscription and product of the gateway key APIM accepted, by name, never the key. The schema
  version stays 1 (the fields are added, none changes meaning)

## Context

The gateway already counts tokens: `llm-emit-token-metric` sends prompt, completion and total tokens per app, model,
environment and entrance to App Insights custom metrics, and the showback workbook sums them (ADR-017). Metrics are
aggregated per minute, kept with the workspace's 30 days and cannot say which call a number came from. That is enough
for showback ("ward-rota used 2 % of the tokens this month"), not for chargeback: a hospital that charges departments
needs **one durable record per call**, kept for the financial year, that a finance team can query and dispute line by
line.

AI Citadel (the local reference `terraform-ai-gateway-landing-zone`: README "usage pipeline", `docs/DEPLOYMENT_GUIDE.md`
§6.10 "Usage and PII audit events (Event Hubs)", `stacks/platform` `usage_pipeline`, fragment `usage-event`) sends one
usage event per request from APIM to Event Hubs with `log-to-eventhub`; a Logic App Standard writes it to Cosmos DB.

The core fact: **metrics are a meter on the wall, the ledger is the till roll.** The meter tells you how much water
the building used this month; the till roll lists every sale, who bought it and what it cost, and you keep it for the
auditors.

## Decision

An **optional** pipeline, off by default and switched per environment: `usage_pipeline_enabled` in aiplz-platform
`environments/<env>/{network,monitoring,gateway}.tfvars` and aiplz-gateway-config `environments/<env>/{apis,
onboarding}.tfvars`. The token metrics and the workbook stay as they are either way.

```text
APIM (both entrances)  --log-to-eventhub, Entra-->  Event Hubs aiplz-usage  --trigger, Entra-->  usage ledger function
  aiplz-usage-event        (private endpoint only)       (Standard, 1 TU, 7 days)   (Flex Consumption, snet-func)
                                                                                         |  Logs Ingestion API (DCE + DCR)
                                                                                         v
                                                              AiplzUsage_CL in log-aiplz-<env>-eus2 (365 days)
```

- **Producer (aiplz-gateway-config).** One JSON event per authenticated request, on both entrances (`/openai` and
  `/foundry/openai`, ADR-050), from one template (`policies/usage-event.xml.tftpl`): the fragment `aiplz-usage-event`
  at the end of outbound and on-error and before the API policy's `caller_not_onboarded`; the same snippet inline
  before the PII step's four refusals and the app fragment's `model_not_allowed` (a fragment cannot include a
  fragment, and `return-response` ends the pipeline before outbound). The logger `usage-eventhub-logger` (type
  `azureEventHub`, the gateway's system identity, no connection string) belongs to the platform's gateway stack, next to
  `appi-logger`, so it exists before the onboarding states, which aiplz-gateway-config applies before `stacks/apis`.
  Calls without a valid token (403 `private_access_only`, 401) leave no event: they stay in `GatewayLogs`, so the
  internet cannot write to the ledger (AI Citadel records key rejections only on request, for the same reason).
- **Event (counts and metadata only).** Field names follow AI Citadel's where they mean the same thing:

  | Field | Column | Meaning |
  |---|---|---|
  | `id`, `timestamp` | `RequestId`, `TimeGenerated` | APIM request ID (GatewayLogs CorrelationId), UTC |
  | `operationId` | `OperationId` | the W3C trace ID of the caller's traceparent (App Insights operation_Id) |
  | `env`, `entrance` | `Environment`, `Entrance` | dev or prod; private or foundry |
  | `app`, `callerKind`, `dataClassification` | `App`, `CallerKind`, `DataClassification` | from the caller registry |
  | `operation`, `deploymentName`, `model` | `Operation`, `DeploymentName`, `Model` | chat or embeddings; the path's deployment; the model the backend reports |
  | `statusCode`, `outcome`, `errorCode` | `StatusCode`, `Outcome`, `ErrorCode` | `response`, `refused` (the gateway answered itself) or `error` (on-error), with the uniform error code |
  | `promptTokens`, `responseTokens`, `totalTokens`, `tokensSource` | same names | from the answer's `usage` block (`response`), the token limit's count for a stream (`token-limit`, estimated) or none |
  | `stream`, `durationMs`, `backendLatencyMs` | same names | streamed or not; time in the gateway; time from forwarding to the backend's answer |
  | `piiEntityCount`, `piiEntities`, `piiMode`, `piiDetector` | same names | entities per label (`{"PERSON": 1}`), never a value; the app's mode and detector (ADR-048) |
  | `apimSubscriptionId`, `apimProduct` | `ApimSubscriptionId`, `ApimProduct` | the subscription and product of the gateway key APIM accepted (ADR-053), never the key |
  | `schemaVersion` | `SchemaVersion` | 1 |

  The request body is never read; of the answer only `usage` and `model`, with `preserveContent`. One file,
  `functions/usage-ledger/usage_schema.json`, defines the columns: the module builds the table and the DCR stream from
  it, the function maps events with it, and tests in both repositories hold the policy to it.
- **Transport (aiplz-platform `modules/usage-pipeline`, monitoring stack).** Event Hubs namespace
  `evhns-aiplz-<env>-eus2-<sfx>`, **Standard, 1 TU** (Basic has no private endpoint, no firewall and one consumer group,
  event-hubs/compare-tiers), local authentication off, public network access off, private endpoint
  `pe-evhns-aiplz-<env>` in the hub's snet-pe with zone `privatelink.servicebus.windows.net` (network stack, hub only)
  and ASG `asg-aiplz-evh-pe-<env>-eus2`; nsg-pe admits snet-apim-out (rule 130) and snet-func (rule 140) on 443 and
  AMQP 5671-5672. Event hub `aiplz-usage`, 2 partitions, 7 days, consumer group `usage-ledger`. The gateway identity
  gets **Azure Event Hubs Data Sender** on the event hub only (gateway stack).
- **Consumer: a Flex Consumption function, not Azure Monitor's own Event Hubs ingestion.** Checked on Learn
  (logs/ingest-logs-event-hub, updated 2026-09-22; event-hubs/event-hubs-ip-filtering; logs/cost-logs): Azure Monitor's
  built-in ingestion is **in preview**, needs the workspace **linked to a dedicated cluster or on a commitment tier**
  (from 100 GB a day, 31-day commitment), and reaches a namespace without public access only when "Allow trusted
  Microsoft services" is on, while the Event Hubs trusted-services list names "Azure Monitor (Diagnostic Settings and
  Action Groups)", not data collection rules. So the function, as the spec's option (b): `functions/usage-ledger`
  (Python 3.12, v2 model), VNet-integrated through `snet-func` (delegated `Microsoft.App/environments`, its own NSG),
  Event Hubs trigger with an identity-based connection, writing through the **Logs Ingestion API** (DCE
  `dce-aiplz-usage-<env>-eus2`, DCR `dcr-aiplz-usage-<env>-eus2`, stream `Custom-AiplzUsage`) to `AiplzUsage_CL` in the
  central workspace, **365 days** interactive retention. One user-assigned identity: Data Receiver on the event hub,
  Storage Blob Data Owner on its own storage account (shared key off, reachable from snet-func through the
  Microsoft.Storage service endpoint and from trusted services only), Monitoring Metrics Publisher on the DCR and App
  Insights. The function keeps only the schema's columns, replaces any text field that is not a short token and any
  `piiEntities` that is not labels and counts: the second guard of the rule. A failed upload is retried (host.json),
  and the event hub keeps unread events for 7 days.
- **Deployment.** Terraform creates the app; the platform CD's stage `platform_<env>_usage_ledger` deploys its code
  after the monitoring stack (`scripts/deploy_usage_ledger.py`): a check job with the plan identity compares the
  package's SHA-256 with the app's `usage-ledger-package` tag, and a deployment job with the apply identity (approval
  on prod) zip-deploys only a changed package, as ADR-033 applies only a changed plan.
- **Rights.** bootstrap's ABAC allow-list for the platform apply identity gains Azure Event Hubs Data Sender
  (`2b629674-e913-4c01-ae53-ef4638d8f975`), Azure Event Hubs Data Receiver (`a638d3c7-ab3a-418d-83e6-5f17a39d4fde`) and
  Storage Blob Data Owner (`b7e6dc6d-f1e8-4753-8033-0f276bb0955b`); Monitoring Metrics Publisher was already on it.
  The plan identities' custom role (ADR-030) gains the list actions azurerm calls while refreshing these resources:
  `Microsoft.Web/sites/config/list/action` (the function's settings), `Microsoft.Storage/storageAccounts/listKeys/action`
  and `Microsoft.EventHub/namespaces/authorizationRules/listKeys/action` (keys that do not work there: shared key and
  local authentication are off).
- **Dashboards.** With the pipeline on, the showback workbook gets a second tab, *Per-request usage*, over
  `AiplzUsage_CL`: tokens per app and model per day, tokens and calls per app per month (for charging), refusals and
  errors by code, top callers. Off, the workbook is the token metrics alone.
- **Proof.** T13 (`scripts/t13_usage_events.py`): after the smoke job, the row of T1's chat call (found by the
  operation ID T1 sends in its traceparent) exists with staff-assistant, gpt-5-mini, outcome response, status 200 and
  T1's token count, no column outside the schema, no text-like value and not T1's marker.
- **Kept in step.** `scripts/tests/test_switches.py` (aiplz-platform CI) fails when network, monitoring and gateway
  tfvars disagree (also for `deid_enabled`), and, next to aiplz-gateway-config, when its tfvars differ;
  `scripts/check_onboarding.py` (aiplz-gateway-config CI) fails when `apis.tfvars` and `onboarding.tfvars` differ.

## Consequences

- **Cost while on** (East US 2, Azure retail prices, 730 hours): Event Hubs Standard 1 TU $0.030/h ≈ **$21.90**, its
  private endpoint $0.01/h ≈ **$7.30**, ingress $0.028 per million events, Log Analytics ingestion $2.76/GB after the
  free 5 GB a month and interactive retention beyond 31 days $0.12/GB-month (an event is well under 1 KB: a million
  calls ≈ 1 GB ≈ $2.76, kept a year ≈ $1.30), Flex Consumption within its monthly free grant (100,000 GB-s, 250,000
  executions) at lab volumes, storage cents: **about $30 a month plus volume**. Off in the lab by default; the
  monitoring stack is kept by lab-down, so a switched-on pipeline costs this every day of the month.
- Two numbers for tokens: metrics (per minute, showback) and the ledger (per call, chargeback). They come from the same
  answers but different paths; reports use one or the other, never their sum.
- Streamed answers carry the token limit's estimated total only (`tokensSource token-limit`); apps in anonymize mode
  cannot stream (ADR-048).
- A refused call before the token (403 `private_access_only`, 401) is not in the ledger; `GatewayLogs` has it.
- Lab compromises (ADR-013): the function and the DCE use public endpoints of Azure Monitor and Entra (no AMPLS, no
  NAT gateway: snet-func keeps default outbound access, nsg-func denies the rest of the internet); the function app's
  SCM site keeps public network access for the Microsoft-hosted CD agent (Entra sign-in only, basic publishing
  credentials off, the site itself admits nobody); the storage account uses a service endpoint, not a private endpoint.
- `# verify on the first deployment`: Standard v2 sends logger traffic through snet-apim-out and resolves the
  namespace privately (no trusted-services path for gateways created after December 2025,
  api-management/breaking-changes/trusted-service-connectivity-retirement-march-2026); which ports the logger and the
  trigger use (443 or AMQP 5671-5672, both open); `log-to-eventhub` never delays or fails a call when Event Hubs is
  unreachable; Flex Consumption in East US 2 with Python 3.12 (`az functionapp list-flexconsumption-locations`); the
  zip deployment to an app whose storage admits snet-func only; the decorator's `consumer_group` and `cardinality`
  arguments; ingestion delay (T13 waits up to 15 minutes); APIM's own Event Hubs metrics are not available on v2, so
  failed sends show as missing rows and in the namespace's incoming-messages metric.

## Production requirements

- Private Azure Monitor ingestion (AMPLS with the DCE), a NAT gateway or firewall for snet-func, private endpoints for
  the function's storage and SCM site, deployment from a self-hosted agent in the VNet.
- Zone redundancy and capacity for the real request rate (auto-inflate or more TUs), alerts on the namespace's
  incoming and the function's failed executions.
- Retention set by the finance policy (interactive for the year, long-term or an export beyond).

## Alternatives considered

- **AI Citadel's Logic App Standard + Cosmos DB**: the production alternative for a document store with upserts by
  request ID and Fabric or Power BI downstream; more to run (an App Service Environment or a Workflow Standard plan,
  Cosmos DB) than a ledger the existing workspace can hold.
- **Azure Monitor's Event Hubs ingestion (no code)**: preview, a commitment tier or dedicated cluster, and a
  trusted-services path not documented for it; reconsider once it is GA without those conditions.
- **Event Hubs Capture to storage**: durable, but Avro files in a storage account, not a table anyone can query.
- **APIM straight to the Logs Ingestion API** (`send-one-way-request` with the gateway's identity): no Event Hubs and no
  function, but no buffer when ingestion fails and an outbound call in every request's pipeline.
- **Metrics only** (the default, the pipeline switched off): aggregated, 30 days, not a ledger.

## Related

- Guide: page 10 (metrics and the ledger), page 12 (*Switch on the usage pipeline*), page 13 (T13), page 15.
- aiplz-gateway-config ADR-040 (what is logged where) and ADR-048 (PII step); ADR-050 (both entrances).
