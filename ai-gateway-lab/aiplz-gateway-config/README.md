# aiplz-gateway-config

**Repository 2 of 3 · owner: gateway operator** (`grp-aiplz-gateway-operators`) · Azure DevOps project `ai-platform`
(with aiplz-platform) · app teams open onboarding pull requests here from their own projects (ADR-047)

The AI gateway's configuration: what the gateway publishes, how it checks every call, and which agents may call it.
The gateway itself (APIM Standard v2, its network, identity, named values and logger) belongs to `aiplz-platform`;
this repository only adds objects inside it, plus each agent landing zone's network attachment.

**In one sentence:** a workload's landing zone is attached once by one YAML file here (its VNet peered to the hub),
and each of its agents gets private access to the models by adding one more YAML file; a reviewed merge adds the agent
to the gateway's allow-list with its own token budget and gives it its own gateway key. A call needs both the agent's
Entra token and its key, and both must belong to the same agent (ADR-053, in aiplz-platform `docs/adr`). Several agents of one workload share one landing zone
and one peering (aiplz-platform ADR-052). A Foundry project's prompt agents get the same pipeline through a second,
public token-and-key entrance (`kind: foundry-project`, ADR-050 in aiplz-platform): Microsoft's managed agent
inference plane calls it, so nothing is peered.

```
 landing zone VNet ─ peering ─► hub ─ private endpoint ─► APIM ──► Foundry (gpt-5-mini, text-embedding-3-small)
   │  each agent's token for api://app-aigw-<env>            │
   │  and its gateway key (header api-key, ADR-053)          ├─   gateway key valid?    401 subscription_key_missing / _invalid
   └─ resolves the gateway via privatelink.azure-api.net     ├─ 1 Entra token?          401 unauthorized
                                                             ├─ 2 oid onboarded?        403 caller_not_onboarded
                                                             ├─   key of that agent?    403 subscription_mismatch
                                                             ├─   model allowed?        403 model_not_allowed
                                                             ├─ 3 token budget left?    429 token_limit / 403 token_quota
                                                             ├─   PII step (ADR-048)    personal data → [[PERSON_1]], [[MRN_1]] ...
                                                             │                          400 streaming_not_supported · 403 pii_blocked
                                                             │                          413 pii_check_too_large · 503 pii_check_unavailable
                                                             ├─ 4 content safety        403 content_blocked (on the masked text)
                                                             ├─ 5-6 APIM's own identity → model (no model keys; the gateway key is removed)
                                                             ├─ 7 token metrics per app, model, env, entrance
                                                             └─ answer: masked completion traced, placeholders restored · 8 uniform errors

 Two entrances, one policy template and the same fragments (ADR-050):
   /openai          azure-openai          kind app              private sources only: 0 not private?  403 private_access_only
   /foundry/openai  azure-openai-foundry  kind foundry-project  public, token and key (Foundry's managed agent inference plane)
 The PII step also masks an agent's tool traffic (tool results, tool-call arguments) and restores the arguments.
```

Only masked text is ever logged: the PII step and the restore write the masked prompt and completion to the central
App Insights with the `trace` policy (`aiplz-content`); request and response bodies are never logged (ADR-040). The
gateway key is masked in every App Insights diagnostic and removed before the call goes to a model (ADR-053).

Guide pages: `../lab-guide/05-ai-gateway.html` (policies), `08-onboarding-an-app.html` (workflow), `09-delivery-pipelines.html`.

## What is here

| Path | What | Owner / reviewers |
|---|---|---|
| `onboarding/<env>/landing-zones/<landing_zone>.yaml` | one file per agent workload's landing zone per environment: owner, PHI boundary (`phi` or `non-phi`), VNet | app teams propose; **Security** and gateway operators review |
| `onboarding/<env>/<app>.yaml` | one file per agent per environment: kind, landing zone, callers, models, limits, data protection | app teams propose; **Security** and gateway operators review |
| `onboarding/schema.json`, `onboarding/landing-zone.schema.json` | the two file formats (JSON Schema); `onboarding/examples/` filled-in examples (a landing zone, an agent, a Foundry project) | gateway operators |
| `stacks/landing-zone` | one Terraform state per landing zone per env: hub peerings, the DNS links, and its Key Vault's DNS record, once for all its agents | gateway operators |
| `stacks/onboarding` | one Terraform state per agent per env: the `app-<app>` fragment, product and subscription `aiplz-<app>` (the gateway key), and the key's delivery: the landing zone's Key Vault (kind `app`) or the Foundry project's gateway connection (ADR-053) | gateway operators |
| `stacks/apis` | one state per env: the `azure-openai` API and, with Foundry prompt agents, `azure-openai-foundry`; backends, shared fragments, diagnostics, caller registries, each agent's product linked to its entrance, the built-in all-access subscription suspended | gateway operators |
| `policies/` | all policy XML (templates and fragments); never edited in the portal | gateway operators (Security for `aiplz-errors`, logging) |
| `apis/azure-openai/` | the published contract: chat completions and embeddings of Azure OpenAI 2024-10-21 only | gateway operators |
| `modules/` | `policy-fragment`, `apim-backend`, `apim-api`, `app-onboarding`, `landing-zone-attachment` | gateway operators |
| `environments/<env>/` | `apis.tfvars`, `onboarding.tfvars`, `landing-zone.tfvars`: deployments (and which are Global), whether de-identification runs, whether the Foundry entrance exists, whether the usage pipeline runs, content safety thresholds, address block | gateway operators |
| `scripts/` | `check_onboarding.py` (CI check), `offline_override.py`, `check_repo_rules.sh`, and their tests | gateway operators |
| `pipelines/` | CI and CD (written by the delivery engineer; `pipelines/stages/deploy.yml` is also used by lab-up/lab-down) | gateway operators |
| `docs/adr/` | ADR-037 to ADR-041, ADR-048 | |

## Onboarding a workload and its agents

A workload (one owner, one data scope, aiplz-platform ADR-052) has one landing zone per environment and one or more
agents in it. The landing zone is attached once; each agent is onboarded with its own file.

Prerequisite: the workload's landing zone exists in that environment **before its files merge**: the workload's own
CD, in its team's Azure DevOps project (for example `agent-staff-assistant-cd` in `agent-sta`, ADR-047), created the
VNet, its Key Vault (with a private endpoint, ADR-053) and the agents' managed identities, and granted
`id-aiplz-gwcfg-apply-<env>` Network Contributor on the VNet.
Without it the plans of this repository fail (the VNet is looked up). After that, lab-up re-applies the landing-zone
and onboarding states before the agents come up again (their `-up` pipeline follows lab-up), and lab-down removes them
after the agents' runtime went off.

1. Once per workload and environment: copy `onboarding/examples/landing-zones/sta.yaml` to
   `onboarding/dev/landing-zones/<landing_zone>.yaml` (the file name is the workload code). Fill in the owner group,
   the `data_boundary` (`phi` when the workload's agents handle `highly_confidential` data, else `non-phi`) and the
   VNet ID (the workload infra's `vnet_id` output; its `landing_zone_attachment` output holds the whole file).
2. Per agent: copy `onboarding/examples/staff-assistant.yaml` to `onboarding/dev/<app>.yaml`. The file name is the
   agent's name; `landing_zone` names the workload's landing zone. Fill in the identity's **object (principal) ID**
   (the workload infra's `onboarding` output per agent, not the client ID). Choose models from
   `environments/dev/apis.tfvars`, the limits, and the **data classification** of the agent's data, which decides how
   the gateway treats personal data (below) and must be on the landing zone's side of the PHI boundary.
3. Run `make onboarding-check` (or let CI do it) and open a pull request. CI checks the files and plans the stacks.
4. Security and a gateway operator review. Merge: `aiplz-gateway-config-cd` applies dev (the landing-zone state, the
   agent's onboarding state, then `apis`). Prod follows the same way with `onboarding/prod/` and the prod approval. A
   second agent of the same workload is step 2 only: no network change.
5. Prove it: T1 (200), T3 (a key without a token: 401), T4 (403 for the probe identity), T5 (429 with Retry-After),
   T7 (token metrics), T11 (a synthetic name, record number and phone come back restored;
   `aiplz-platform/scripts/t11_pii_logs.py` finds only placeholders in the traces), and no key: 401
   `subscription_key_missing`; guide page 13. The agent reads its key from its landing zone's Key Vault at run time
   (secret `aiplz-gateway-key-<app>`): nobody copies it anywhere.

### The landing-zone file, field by field

| Field | Rule | Becomes |
|---|---|---|
| `landing_zone` | = file name; the workload code, 2-6 lowercase letters or digits | peerings `peer-hub-to-agent-<landing_zone>`, `peer-agent-<landing_zone>-to-hub`, DNS links `link-agent-<landing_zone>` (gateway and Key Vault zones), the landing zone Key Vault's A record |
| `env` | = the folder above `landing-zones/` (`dev` or `prod`) | the environment the landing zone is attached to |
| `owner_group` | an Entra group name (`grp-...`) | the workload's one owner: every agent file naming the landing zone repeats it |
| `data_boundary` | `phi` or `non-phi` | which agents may join: `highly_confidential` only in `phi`, every other classification only in `non-phi` |
| `network.vnet_id` | ARM ID of a VNet in the lab subscription, inside the env block (dev `10.60.0.0/20`, prod `10.60.16.0/20`), not overlapping the hub, named by no other landing-zone file | peerings both ways, DNS zone link |

The hard boundaries of a workload (ADR-052): one owner (another team's agent gets its own landing zone) and one side of
the PHI boundary (PHI and non-PHI agents never share a landing zone). The same rules hold in CI, in `stacks/landing-zone`
and in `stacks/onboarding`.

### The agent file, field by field

| Field | Rule | Becomes |
|---|---|---|
| `app` | = file name; 2-40 lowercase letters, digits, single hyphens | fragment `app-<app>`, product and subscription `aiplz-<app>`, secret `aiplz-gateway-key-<app>`, token-limit counter key, metric dimension `app` |
| `kind` | optional: `app` (default) or `foundry-project` (only where `foundry_agents_enabled`) | the entrance the callers are admitted on: `/openai` (app) or `/foundry/openai` (a Foundry project's prompt agents, ADR-050) |
| `landing_zone` | required: a landing zone of the environment with the same `owner_group`, on the agent's side of the PHI boundary | nothing new on the network: the landing zone's own file attached it (ADR-052); where the key goes: its Key Vault (kind `app`) or the project's connection in its Foundry account (ADR-053) |
| `env` | = folder (`dev` or `prod`) | the environment the app is attached to |
| `owner_group` | an Entra group name (`grp-...`) | shown in the fragment and in showback |
| `data_origin` | `synthetic` only | the lab handles made-up data only, whatever the classification says |
| `callers[].name`, `.object_id` | 1-10 identities; lowercase object IDs, each in one file per environment; for a Foundry project exactly one, the project `proj-agent-<landing_zone>-<code>-<env>` (its system-assigned identity) | the token `oid` allow-list; each caller may read the agent's key (Key Vault Secrets User on that one secret) |
| `models` | deployments of the environment | otherwise 403 `model_not_allowed` |
| `limits.tokens_per_minute` | positive integer | `llm-token-limit`: over it, 429 with Retry-After |
| `limits.tokens_per_month` | integer, at least the per-minute limit | monthly quota: used up, 403 `token_quota` |
| `content_safety.prompt_shields` | `true` or `false` | Prompt Shields and harm categories on chat calls |
| `data_protection.data_classification` | required: `public`, `general`, `confidential`, `highly_confidential` (Microsoft Purview's default sensitivity labels) | the default `pii_mode` and the modes the app may choose (table below); `data-classification` in the fragment, the content traces and the `PII Entities` metric |
| `data_protection.pii_mode` | optional: the classification's default, or another mode it allows | the PII step (ADR-048): `anonymize` mask and restore (streaming refused), `block` refuse with 403 `pii_blocked`, `detect` count only, `off` nothing |
| `data_protection.detector` | optional: `language` (default) or `deid` (only where the environment runs de-identification) | what finds the personal data: Azure AI Language, or the Health Data Services de-identification service (the 18 HIPAA identifiers and more) |
| `data_protection.extra_categories` | optional: `Age`, `Date`; with `deid` also `Hospital`, `Organization`, `Profession` (each once) | detected on top of the defaults; they carry clinical meaning, so they are opt-in |
| `data_protection.log_content` | optional: `true` (default) or `false` | masked prompt and completion in the traces, or sizes and counts only |
| `key_generation` | optional positive integer, default 1 | raise it to roll the agent's gateway key now (keys also roll every 60 days on their own, ADR-053) |

The data classification decides the PII mode (ADR-048): controls follow the classification of the data, as the Cloud
Adoption Framework asks. AI Citadel's access contracts make PII masking a per-use-case opt-in; here the classification
is required and protection is the default, so an app sends personal data unmasked only by declaring data that needs
it (`highly_confidential`):

| `data_classification` | Meant for | Default `pii_mode` | Also allowed |
|---|---|---|---|
| `public`, `general` | data that must never hold PHI (demos, analytics, public content) | `block` | `anonymize` |
| `confidential` | business data where PHI may arrive by accident (admin and HR assistants, e.g. staff-assistant) | `anonymize` | `block` |
| `highly_confidential` | apps that need real patient data (clinical assistants) | `off` | `anonymize`, `block` |

`detect` (forward the original, log masked) is allowed for any classification in dev, and in prod for
`highly_confidential` only. A `highly_confidential` app that lists a Global deployment (`global_model_deployments` in
`environments/<env>/onboarding.tfvars`: gpt-5-mini) gets a warning, not an error: production PHI belongs on Data Zone or
regional deployments; the trial has no Data Zone chat quota (lab compromise "PHI apps on Global deployments").

**The detector** (ADR-048): Azure AI Language by default. Where the platform runs the optional Azure Health Data
Services de-identification service (`deid_enabled`, false in the lab, in aiplz-platform's and this repository's
`environments/<env>`), an app may set `detector: deid`: one real-time `Tag` call instead of Language, the same masking,
restore, traces and errors. A `highly_confidential` app that masks with Language where `deid` is available gets a
warning. Switching it on: register `Microsoft.HealthDataAIServices` (guide 1.3), set `deid_enabled = true` in the
platform's network, ai-services and gateway tfvars and run its CD, then in `environments/<env>/apis.tfvars` and
`onboarding.tfvars` here.

The same rules are enforced three times: by the JSON Schema, by `scripts/check_onboarding.py` (which adds the
cross-file rules and says the classification, detector and landing-zone rules in words) and by Terraform preconditions in
the stacks, so a plan never relies on CI alone. An agent file never carries a `network` block.

### A Foundry project (kind `foundry-project`)

Foundry Agent Service prompt agents can use models behind our gateway through a project connection; the runtime calls
the gateway from Microsoft's managed agent inference plane, not from a VNet (ADR-050). Where the platform switched the
Foundry entrance on (`foundry_agents_enabled`, true in dev and prod), the app team onboards its Foundry project with a
file of `kind: foundry-project` (`onboarding/examples/staff-assistant-foundry.yaml`): no network, the workload's
`landing_zone` (whose Foundry account holds the project; the owner and PHI-boundary rules apply), the project as the one
caller with its identity's object ID (the landing zone template's output for that agent of kind `foundry`), models,
limits and `data_protection` as for any app. The onboarding state writes the project's gateway connection
(`ApiManagement`, target `/foundry/openai`, the gateway audience, and the agent's key as its `api-key` header, ADR-053).
The project's prompt agents then call `/foundry/openai` with the project's managed identity token for
`api://app-aigw-<env>` and that key; everything after that is the same pipeline: caller registry (on that entrance
only), model allow-list, token limit, PII step (the agents' tool calls and tool results included), content safety,
traces with `entrance=foundry`, restore, uniform errors. `/openai` keeps refusing every public source with 403
`private_access_only`, so the private path is unchanged.

### Offboarding

An agent: open a pull request that deletes `onboarding/<env>/<app>.yaml`. CI plans the removal; after the merge the CD
pipeline re-applies `apis` (the include disappears from the registry), then destroys that agent's onboarding state (its
fragment, product and subscription, so its key stops working at once; its Key Vault secret is left to expire). From
then on a call from that agent fails with 401 or 403; the other agents of its landing zone keep working.

A landing zone: only once no agent file of the environment names it, delete
`onboarding/<env>/landing-zones/<landing_zone>.yaml` (in the same pull request as its last agents, or after them). The CD
destroys its state last, after the agents' states: both peerings and the DNS link go, and from then on the VNet cannot
resolve or reach the gateway. CI and `stacks/landing-zone` refuse the deletion while an agent still names it. Only then
may the app team destroy its landing zone. Prod follows after its approval.

## How the pipelines run this repository

Contract with `pipelines/` (brief 5.11). Every root gets `TF_VAR_subscription_id`, `TF_VAR_tenant_id`,
`TF_VAR_environment`, `TF_VAR_location`, `TF_VAR_name_suffix`; backend `tfstate-gateway-config`.

| Step | Root | Extra input | Var file | State key |
|---|---|---|---|---|
| 1, per landing-zone file | `stacks/landing-zone` | `TF_VAR_landing_zone_file=<abs>/onboarding/<env>/landing-zones/<landing_zone>.yaml` | `environments/<env>/landing-zone.tfvars` | `<env>/landing-zones/<landing_zone>.tfstate` |
| 2, per agent file | `stacks/onboarding` | `TF_VAR_onboarding_file=<abs>/onboarding/<env>/<app>.yaml` | `environments/<env>/onboarding.tfvars` | `<env>/onboarding/<app>.tfstate` |
| 3 | `stacks/apis` | `TF_VAR_onboarding_dir=<abs>/onboarding/<env>` | `environments/<env>/apis.tfvars` | `<env>/apis.tfstate` |
| 4, per agent orphan | `stacks/onboarding` (destroy, or apply with the missing path) | path of the deleted file | as step 2 | each `<env>/onboarding/*.tfstate` without a file |
| 5, per landing-zone orphan | `stacks/landing-zone` (destroy) | path of the deleted file | as step 1 | each `<env>/landing-zones/*.tfstate` without a file |

The last stages of `pipelines/stages/deploy.yml` (mode up) are `plan_gwcfg_<env>_landing_zone_orphans` and
`apply_gwcfg_<env>_landing_zone_orphans`. lab-down destroys `stacks/apis` first, then every onboarding state, then every
landing-zone state. Plans use `id-aiplz-gwcfg-plan-<env>` (Reader), applies `id-aiplz-gwcfg-apply-<env>` (API Management
Service Contributor on APIM, Network Contributor on the hub and landing zone VNets, Private DNS Zone Contributor on the
gateway and Key Vault zones, and on each workload's resource group the custom role aiplz Gateway Key Writer and the
right to grant Key Vault Secrets User only; aiplz-platform `bootstrap`, ADR-053). The stacks find APIM, the hub VNet, the DNS zone and the Foundry account by name through
`aiplz-platform/modules/naming` (`?ref=v1.0.0`); there is no remote state.

## Offline checks (no Azure needed)

Tools: Terraform 1.14.5 (`.terraform-version`), tflint with the azurerm ruleset 0.33.0, checkov, Python 3.12+ with
`requirements-dev.txt`, optionally terraform-docs. A checkout of `aiplz-platform` next to this folder.

```sh
make offline            # writes git-ignored zz_offline_override.tf: the naming module comes from ../aiplz-platform
make all                # fmt-check, rules, offline, validate, test, lint, checkov, python, onboarding-check
make all TF_DATA_ROOT=/tmp/tfdata TFLINT=/path/to/tflint PYTHON=.venv/bin/python   # tool paths are overridable
make offline-clean      # before committing (the files are git-ignored anyway)
```

`TF_DATA_ROOT` keeps every `.terraform` folder outside the repository (it lives in OneDrive). `make lock` refreshes the
committed stack lock files for `linux_amd64` and `darwin_arm64`; `make docs` regenerates the README tables.

## How APIM behaves here

APIM accepts `llm-token-limit` inside a `<choose>` in a fragment and the multi-line `@{ }` expressions as rawxml; a
token-limit refusal reaches `on-error` with 429 and the retry interval (ADR-040). APIM stores an operation's URL
template with its query string, so the content safety fragment matches the chat operation by prefix. The backend's
managed identity credentials replace the caller's `Authorization` header. A policy may not call a member on
`System.Object` (`Convert.ToString`, not `.ToString()`). APIM checks the subscription key before any policy runs, so a
missing or wrong key reaches `on-error` as 401 with `context.LastError.Source` `authorization` (reason
`SubscriptionKeyNotFound` or `SubscriptionKeyInvalid`); `aiplz-errors` turns it into `subscription_key_missing` or
`subscription_key_invalid` (ADR-053).

The PII step calls Azure AI Language on the Foundry account's own host with `send-request` and
`authentication-managed-identity` (APIM's identity holds Cognitive Services User on the account), reads and rewrites
the JSON message text only, and refuses rather than forwards anything it could not check. Its expressions use only
members APIM allows (no `Regex.Escape`, no member calls on `System.Object`).

Marked `verify on the first deployment` in the code: `llm-content-safety` refusals (Prompt Shields, T6) reaching
`on-error` as 403 `content_blocked`; token metrics in `customMetrics` with the app, model, env and entrance dimensions
(T7); analyze-text answering APIM's identity over the private endpoint, and the `trace` policy's output reaching App
Insights `traces` on Standard v2 (T11); calls through the private endpoint showing the app's private address or a
private endpoint connection to the `/openai` source rule (T1, T2); the Foundry project's token carrying our gateway
audience and its calls not streaming (T12, ADR-050); usage events reaching the event hub from Standard v2 without
delaying a call (T13, aiplz-platform ADR-051); key errors reaching `on-error` with the reasons above (ADR-053).

## Usage events (optional)

Where the platform runs the per-request usage pipeline (aiplz-platform ADR-051; `usage_pipeline_enabled`, false in
the lab, in aiplz-platform's and this repository's `environments/<env>`), both entrances send one usage event per
authenticated request to the platform's Event Hubs logger `usage-eventhub-logger`, and the platform's usage ledger
function writes it to `AiplzUsage_CL` in the central workspace (365 days). One template, `policies/usage-event.xml.tftpl`:
the fragment `aiplz-usage-event` at the end of outbound and on-error and before `caller_not_onboarded`, and the same
snippet inline before the PII step's refusals and the app fragment's `model_not_allowed` (a fragment cannot include a
fragment). The event carries counts and metadata only: app, kind, classification, the APIM subscription and product
names (never the key), operation, deployment, model, status,
outcome (`response`, `refused`, `error`) and error code, tokens from the answer's `usage` block, timings, PII entity
counts per label; never message text or a personal data value (`stacks/apis` test `usage_event_never_carries_message_fields`,
`scripts/tests/test_usage_event_fixture.py`). Calls without a valid token leave no event. Switching it on: set
`usage_pipeline_enabled = true` in the platform's network, monitoring and gateway tfvars and run its CD (event hub,
function, logger), then in `environments/<env>/apis.tfvars` and `onboarding.tfvars` here (`scripts/check_onboarding.py`
keeps the two equal); test T13 proves it.

## Decisions

ADR-037 onboarding, one state per app (and one per landing zone); keyless towards Azure · ADR-038 caller registry in the API policy · ADR-039 minimal vendored
API surface · ADR-040 uniform errors, no body logging · ADR-041 golden-file policy tests and hash-triggered updates ·
ADR-048 PII/PHI anonymisation at the gateway. ADR-050 (Foundry prompt agents through a public, identity-only gateway
entrance), ADR-051 (per-request usage events through Event Hub, optional), ADR-052 (one landing zone per agent
workload; several agents per landing zone) and ADR-053 (products and subscription keys on top of Entra identity) are in
aiplz-platform `docs/adr`.
The design decisions before them: lab guide page 15 (ADR-001 to ADR-027).
