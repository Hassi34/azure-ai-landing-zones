# ADR-050: Foundry prompt agents through a public, identity-only gateway entrance

- Status: Accepted (2026-12-07)
- Repository: aiplz-platform (`stacks/gateway`, `modules/agent-landing-zone`, `modules/governance`, `scripts/t2`,
  `t9`, `t10`, `t12`); aiplz-gateway-config (`stacks/apis`, the policies, onboarding kind `foundry-project`);
  agent-staff-assistant (`infra`, a Foundry agent in `infra/agents.tf`)
- Builds on: ADR-006 (private gateway), ADR-035 (two-pass close), ADR-036 (guardrails), ADR-049 (tracing by default),
  aiplz-gateway-config ADR-037, ADR-038, ADR-040 and ADR-048
- Amends: ADR-035 (the close follows a switch), ADR-036 (models only through the gateway), ADR-031 and ADR-047 (the
  template's optional Foundry project), ADR-049 (no App Insights on that project); aiplz-gateway-config ADR-037 and
  ADR-038 (onboarding kind, a registry per entrance), ADR-039 (the second API), ADR-040 and ADR-048 (tool calls, the
  entrance)
- Amended (2026-12-08, ADR-052): one Foundry resource per landing zone (per agent workload), created with the
  workload's first agent of kind `foundry`, and one Foundry project per Foundry agent; the standard setup's stores are
  shared by the landing zone's projects
- Amended (2026-12-09, ADR-053): the Foundry entrance is no longer identity-only: a call also needs the project's own
  gateway key (APIM subscription key, header `api-key`), bound to the project's identity. The project's gateway
  connection moves from the landing-zone template to the project's onboarding state in aiplz-gateway-config, which
  creates it with the managed-identity token for our audience and the key as a custom header in a write-only body,
  and rewrites it when the key rotates. A `foundry-project` file names its `landing_zone` and exactly one caller, the
  project. T2 without a key: 401 `subscription_key_missing` on both entrances

## Context

Foundry Agent Service runs prompt agents for us: instructions, tools and conversation state, no container to build.
The platform must keep its promise for them too: every model call goes through the gateway, with the caller registry,
the model allow-list, the token limit, the PII/PHI masking and the masked traces. Foundry can use models behind our
own gateway through a project connection ("connected models", Agents v2 prompt agents only, not hosted agents), but
the runtime calls the gateway **from Microsoft's managed agent inference plane, not from our VNet**: "the gateway must be
reachable from that managed inference plane" (Learn, *Bring your own model to Foundry Agent Service*,
learn.microsoft.com/azure/foundry/agents/how-to/ai-gateway, and *connected models*). Microsoft's tested sample
(foundry-samples `infrastructure-setup-bicep/16-private-network-standard-agent-apim-setup/extensions/byom-cross-region`)
uses APIM Standard v2 with public network access on; a gateway reachable only through a private endpoint is not
documented to work. ADR-006 makes the gateway private. Foundry prompt agents are a requirement in dev and prod,
and the Foundry runtime is a standard way to run agents on this platform.

The core fact: **the gateway gets a second door for Foundry, and that door checks who you are, never where you come
from; the first door still checks where you come from.** Like a hospital with a staff entrance on the car park side:
the badge reader opens it only for registered badges, and the inside corridors and rules are the same as from the
main hall, while the main hall's doors still open only from inside the grounds.

```
 agent landing zone (VNet) ── private endpoint ──► APIM  /openai          0 private source? else 403 private_access_only
                                                     │                     1 token · 2 registry (kind app) · ...
 Foundry project (Agent Service v2 prompt agents)    │
   └─ managed agent inference plane ─ internet ────► APIM  /foundry/openai 1 token · 2 registry (kind foundry-project) · ...
        token of the project identity                │     same template, same fragments: model allow-list, token
        for api://app-aigw-<env>                      │     limit, PII step (tool calls too), content safety,
                                                     ▼     masked traces (entrance=foundry), restore, uniform errors
                                              platform Foundry account (private endpoint): the only model deployments
```

## Decision

**New Microsoft Foundry only.** A Foundry resource (`Microsoft.CognitiveServices/accounts`, kind `AIServices`,
project management on) with Foundry projects (`accounts/projects`) and Foundry Agent Service v2 prompt agents (project
endpoint, Agents v2 and the Responses API). No Azure Machine Learning hub or workspace, no classic assistants and
threads; Azure Policy denies ML workspaces in the subscription (below).

- **Gateway (aiplz-platform `stacks/gateway`)**: a per-environment switch `foundry_agents_enabled` (default false; dev
  and prod true). When true the gateway keeps its private endpoint and also keeps public network access on after pass 2
  (ADR-035); when false nothing changes and pass 2 closes it, so a private-only gateway stays one tfvars line away. T9
  checks that Azure's value matches the switch. Prod changes of the entrance (the switch, the second API, a Foundry
  project's onboarding file) go through the normal prod approvals of both pipelines.
- **Two entrances, one template (aiplz-gateway-config `stacks/apis`)**: `azure-openai` at `/openai` and, where the
  switch is on, `azure-openai-foundry` at `/foundry/openai`, both rendered from `policies/api-azure-openai.xml.tftpl`
  with the same operations (chat completions, embeddings) and fragments. The API policy sets `aiplz-entrance`
  (`private` or `foundry`). Differences:
  - `/openai` first proves the call is private: it came through the private endpoint
    (`context.Request.PrivateEndpointConnection`) or from the environment's address block
    (`private_source_ranges`: dev `10.60.0.0/20`, prod `10.60.16.0/20`, the platform's `environment_address_block`).
    Either alone is proof, because no internet address is inside those ranges. Anything else gets 403
    `private_access_only` before the token is read (ADR-040's error shape). T2 proves it from the internet.
  - `/foundry/openai` has no source rule: identity only (Entra token for `api://app-aigw-<env>`, caller registry).
  - Each API's caller registry lists the onboarding files of its kind, each app fragment matches only on its own
    entrance (`aiplz-entrance`), and each API checks `caller-kind`: an app's identity gets 403 `caller_not_onboarded`
    on the Foundry entrance and a Foundry project's on `/openai`, before any limit counts.
  - Traces (`aiplz-content`) and token metrics carry `entrance`. The `PII Entities` metric keeps its five dimensions
    (the most `emit-metric` allows); the entrance is in the traces.
- **Onboarding (aiplz-gateway-config)**: `kind: app | foundry-project` (default `app`). A `foundry-project` file has no
  `network` block (no VNet, so no peering and no DNS link), carries the project identity's object ID as its caller and
  the usual models, limits and `data_protection`; it is accepted only where the switch is on. Schema,
  `check_onboarding.py`, the onboarding module and both stacks enforce it.
- **Tool calls (every app, both entrances)**: the PII step masks role `tool` message content and the string values of
  assistant `tool_calls[].function.arguments` (JSON text, values masked inside it), and the restore puts the values
  back into the answer's content and tool-call arguments, so tools run with the real values (aiplz-gateway-config
  ADR-048).
- **The template's Foundry agents (`modules/agent-landing-zone`, an `agents` entry of kind `foundry` with its
  `models`, plus the landing zone's `foundry` settings; none by default)**: one Foundry resource per landing zone (local
  auth off, custom subdomain, project management on, no model deployments, its own endpoint public but closed by
  `networkAcls` Deny except `allowed_ip_ranges`) and, per Foundry agent, one project with a system-assigned identity
  and the project's connection to the gateway (azapi, `accounts/projects/connections@2025-06-01`, AI Citadel's
  access-contract shape): category `ApiManagement`, target `https://<apim>.azure-api.net/foundry/openai`, authType
  `ProjectManagedIdentity` with audience `api://app-aigw-<env>`, metadata `deploymentInPath = "true"`,
  `inferenceAPIVersion = "2024-10-21"`, the agent's static `models` list (no discovery calls). Agents name a model
  `aiplz-gateway/<deployment>`. Output `agents[<agent>].principal_id` goes into the agent's onboarding file. Names come
  from `modules/naming` (`landing_zone.foundry_*`, `agents[<code>].foundry_project`).
- **`foundry_setup = "basic" | "standard"`** (default `basic` for the lab's cost):
  - `basic`: agent state (conversations, files, vector stores) in Microsoft-managed storage, retained 60 days; nothing
    else to run.
  - `standard`: Cosmos DB (serverless), Storage and AI Search in the landing zone (once, shared by its projects),
    Entra-only, each project identity's roles on them (Cosmos DB Operator and Cosmos DB Built-in Data Contributor, Storage Blob Data Contributor, Search
    Index Data Contributor, Search Service Contributor; the agent apply identity's ABAC allow-list holds exactly the four
    Azure RBAC roles among these, and no Cognitive Services role: the Cosmos DB data role is a Cosmos DB SQL role
    assignment, outside Azure RBAC), declared on each project as its **capability settings** (`documentStore`,
    `blobStore`, `vectorStore`, api-version 2026-07-15-preview), the mechanism Learn names instead of capability
    hosts ("Configure agent capability settings"; the capability hosts article is kept for reference). Public
    networking with trusted-service bypass and `allowed_ip_ranges` on Storage and AI Search (Azure Policy 037eea7a
    needs AI Search's IP rules).
- **No App Insights connection on the project** (PHI-safe default). Foundry's server-side tracing records user input,
  model input and output and tool arguments and results whenever App Insights is connected to the project, with no
  content switch; the content lands in the `AppGenAIContent` table. The gateway's masked traces are the record. A team
  that needs the agents' own traces connects a dedicated App Insights whose `AppGenAIContent` table is protected
  (Privileged Monitoring Data Reader only) and keeps the platform App Insights unconnected.
- **Models only through the gateway (Azure Policy, ADR-036 amended)**: model deployments are denied outside the
  platform's AI services resource groups (built-in *Not allowed resource types*, `notScopes` = `rg-aiplz-ai-<env>`),
  AI accounts other than Foundry resources (kind `AIServices`) are denied there too (custom definition), and Azure
  Machine Learning workspaces are denied everywhere. A landing zone's Foundry resource can host prompt agents and
  nothing that answers a model call itself. T10 tries a model deployment in an agent resource group.
- **T12** (`scripts/t12_foundry_agent.py`): with the owner's `az login`, create a prompt agent version in the project
  with model `aiplz-gateway/gpt-5-mini`, ask it to repeat T11's synthetic patient data, expect the real values back,
  then find the gateway's `aiplz-content` traces of that call (`entrance=foundry`) and judge them as T11 does:
  placeholders present, originals absent. T2 and T9 follow the switch (below).

## Consequences

- **The one rule has one exception, and it is named.** App → gateway → model stays private end to end for `/openai`.
  The Foundry entrance crosses the internet from Microsoft's managed inference plane to APIM; the gateway → model hop
  stays private. Internet exposure of that entrance is guarded by Entra ID (token for our gateway app), the caller
  registry (object IDs of onboarded Foundry projects only) and the onboarding kind, not by the network.
- **No WAF and no DDoS layer in the lab** (lab compromise "Public Foundry entrance without WAF"): an Application Gateway
  WAF v2 or Front Door Premium costs about $300 a month or more, beyond the trial. Anonymous requests still cost APIM
  capacity before the token check refuses them.
- **Foundry tracing holds PHI if App Insights is connected to a project** (above): off by default, protected table
  when on.
- **Basic setup keeps agent state in Microsoft-managed storage for 60 days**, outside our tenant's control. Standard
  setup keeps it in the landing zone.
- **Residual risk**: a team's Foundry resource still exposes non-model AI APIs (for example Language or Vision) to
  identities that hold a data role on it. Only the project's own identity gets such a role, and the team's apply
  identity cannot grant Cognitive Services roles (its ABAC allow-list), so a team cannot open that path itself.
- Size: agent histories with tool results reach the PII step's limit (25,000 characters with Language) sooner: 413
  `pii_check_too_large`; the agent must keep its history short.
- `/openai` depends on the private-source rule; if APIM reported neither a private endpoint connection nor the app's
  private address, every app call would get 403 `private_access_only` (T1 would show it at once).
- **verify on the first deployment**:
  - calls through the private endpoint show a `PrivateEndpointConnection` or the app's private address (T1, T2);
  - Foundry requests a token for the custom audience `api://app-aigw-<env>` (T12). Fallback if it does not: audience
    `https://cognitiveservices.azure.com` on the connection, add it to `aiplz-validate-token`'s audiences for the
    Foundry entrance only, and rely on the caller registry (the project identity's `oid`) as the gate;
  - Foundry's calls to the gateway do not stream (anonymize mode refuses `"stream": true`; if they stream, the app's
    `pii_mode` must be `block`, which needs no restore);
  - the static `models` list format and `deploymentInPath` give `/deployments/<name>/chat/completions?api-version=2024-10-21`;
  - the Foundry resource's `networkAcls` (Deny, `allowed_ip_ranges`, trusted services) leave the agent service working;
  - standard setup: capability settings accept the stores with the roles above, serverless Cosmos DB covers the
    agent containers, and the managed plane reaches the stores through the trusted-service bypass;
  - Azure Policy refuses a deployment in an agent resource group before the parent account is looked up (T10);
  - the Agents v2 and Responses REST routes and api-version T12 uses (flags of the script).

## Production requirements

- **Standard setup for apps classed `confidential` and `highly_confidential`**: agent state with PHI stays in the
  landing zone (Cosmos DB, Storage, AI Search with customer-managed keys), with private networking (Agent Service VNet
  injection, private endpoints for the stores and the Foundry resource).
- **A WAF and DDoS layer in front of the public entrance**: Application Gateway WAF v2 or Front Door Premium in front of
  `/foundry/openai` (rate limits, OWASP rules, bot protection), and APIM IP restrictions for the managed agent inference
  plane if Microsoft publishes its ranges (a service tag).
- **Foundry tracing only into a protected `AppGenAIContent` table** (Privileged Monitoring Data Reader), never into the
  platform's shared App Insights.

## Alternatives considered

- **Keep the gateway private; Foundry out of scope**: the simplest and the strongest network boundary, but prompt agents
  would have to use models directly in their Foundry resource, outside the registry, limits, masking and traces, which
  the guardrails forbid; or not exist at all, against a stated requirement.
- **Container Apps agents only** (ADR-007): every agent through the private path, but every team writes, builds and
  runs an agent runtime the Foundry service already provides.
- **One public API for everyone**: simpler policies, but the private path would lose its network boundary; the separate
  entrance keeps `/openai` refusing the internet.
- **Foundry capability hosts** (account and project `capabilityHosts`, as the agent-landing-zone reference uses them):
  Learn points to capability settings and keeps the capability hosts article for reference.
- **A self-hosted gateway inside the agent subnet**: Learn says placement in the delegated agent subnet gives no ingress
  for managed connected-model inference.

## Related

ADR-006 · ADR-007 · ADR-035 · ADR-036 · ADR-049 · aiplz-gateway-config ADR-037, ADR-038, ADR-040, ADR-048 · tests T2,
T9, T10, T12 · guide pages 01, 03, 04, 05, 07, 08, 11, 12, 13, 15.
