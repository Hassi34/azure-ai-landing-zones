# zava-staff-knowledge-assistant — Design

Status: **written** (code and tests, 2026-11-16); nothing deployed. Decisions: [adr/README.md](adr/README.md) ·
template: [../../zava-ai-platform/docs/design.md](../../zava-ai-platform/docs/design.md#part-b--agent-landing-zone) ·
overall: [../../zava-platform/docs/architecture.md](../../zava-platform/docs/architecture.md) ·
other repositories' changes: [handover-to-platform.md](handover-to-platform.md)

## 1. Purpose (ADR-0001)

Answers hospital staff questions from synthetic policies, SOPs and formulary documents, limited to what
the signed-in user may see. First application; proves portal → gateway → agent → knowledge. Owned by its
app team (`App-ska-Owners`, `App-ska-Devs`). Holds the agent code and the landing zone instance built from
`zava-ai-platform/agent-landing-zone` (relative path now, pinned tag later — ADR-0100); modules and
pipeline templates come from `zava-platform` (platform ADR-0090).

## 2. Placement

| | dev | prod |
|---|---|---|
| Management group | `zava-corp-phi` | `zava-corp-phi` |
| Subscription | `sub-ska-dev` ($75) | `sub-ska-prod` ($75) |
| Region / spoke | East US 2, `vnet-ska-dev-eus2-001` /22 from non-prod pool | East US 2, `vnet-ska-prod-eus2-001` /22 from prod pool |
| Criticality (RPO/RTO) | Tier2 | Tier1: RPO 1 h, RTO 4 h (platform ADR-0063) |
| State | vended account, container `dev`, key `infra.tfstate` | container `prod`, key `infra.tfstate` |
| Pipeline identities | `id-ska-plan|apply-dev-eus2-001` | `id-ska-plan|apply-prod-eus2-001` |

State, pipeline identities, service connections (`sc-ska-<env>-plan|apply`), `vg-ska-<env>` and the
`ska-<env>` environment come from vending (platform ADR-0085, ADR-0254).

## 3. Knowledge (ADR-0002, ADR-0003)

| Source | Content | Access |
|---|---|---|
| Blob Storage | 20 synthetic policies, SOPs, formulary sections (ADR-0106) | indexed into `ska-knowledge`; all staff |
| SharePoint Online (Zava M365) | synthetic intranet sites (`knowledge/sharepoint-seed`) | indexed into `ska-sharepoint` with permissions; off until the platform's app registration exists (ADR-0109) |

The SharePoint indexer uses an app registration with Graph read rights from `zava-platform/identity`,
signed in through a federated credential of the Search identity (no secret). The indexer runs in AI Search's
own environment, so it needs no hub firewall rule. Embeddings come through the gateway under the Search
service's own contract (ADR-0107).

## 4. Consumption and values

- Users use the assistant through the shared agent portal.
- The agent is published through the AI gateway (A2A: the agent endpoint enables the A2A protocol and an agent
  card, ADR-0116) and calls models via the Foundry APIM connection `ai-gateway` (model `ai-gateway/gpt-5-nano`).
- No web grounding (Corp-PHI; ADR-0104).
- Tags: `DataClassification = PHI`, `ComplianceScope = HIPAA`, `Owner = App-ska-Owners`,
  `CostCenter = clinical-apps`, `Application = staff-knowledge-assistant` (ADR-0004).
- Gateway contracts (in `zava-ai-gateway-config`): dev 10k TPM / 1M per month; prod 20k TPM / 2M;
  AI Search embeddings 50k TPM (ADR-0004). PHI contracts need AI-Platform-Ops + Security-Ops approval.
- Evaluation: 53 Q&A pairs + 13 out-of-scope / should-refuse / permission-trimming cases, versioned in this
  repository (ADR-0005, ADR-0110); owner review pending.

## 5. Infrastructure — `infra/` (ADR-0100, ADR-0101)

```text
data: vnet-ska-<env>-eus2-001, rt-ska-<env>-eus2-001 (rg-ska-network-<env>-eus2-001)   ← vending
data: id-ska-apply-<env>-eus2-001 (rg-tfstate-ska-<env>-eus2-001)                        ← vending
module agent_landing_zone (../../zava-ai-platform/agent-landing-zone)
  rg-ska-<env>-eus2-001 · subnets agent /24, pe /25, acr /27 · aif-ska-<env>-eus2-<sfx> + proj-ska-assistant-<env>-eus2-001
  ai-gateway connection (ProjectManagedIdentity + contract key) · srch-, cosmos-, st…agent, st…docs (policies, sops, formulary)
  cr…, appcs-, kv-, appi-ska-<env>-eus2-001 (AI trace workspace, hub AMPLS)
azurerm_role_assignment.data_plane   release identity: Blob Data Contributor (docs), Search Service Contributor,
                                     Search Index Data Reader, Azure AI User (project); Foundry account: Search Index Data Reader
output release_settings              → release pipeline (ADR-0113)
```

Inputs per environment: gateway endpoint, audience and models (`environments/<env>/infra.tfvars`; placeholders
stop the plan) and the contract key as `TF_VAR_ai_gateway_subscription_key` (ephemeral, read from the gateway
Key Vault by the pipeline — ADR-0102).

## 6. Knowledge — `knowledge/` (ADR-0105–ADR-0109)

| Object | Blob (on) | SharePoint (off) |
|---|---|---|
| Index | `ska-knowledge`: chunk key, parent, doc_id, title (`DOC-ID: Title`), content, 1,536-d vector, category, department, version, effective date, audience, url; HNSW cosine; semantic config | `ska-sharepoint`: same core + `UserIds`/`GroupIds` permission filters, `permissionFilterOption: enabled` |
| Data sources | `ska-blob-{policies,sops,formulary}`: Search identity (`ResourceId=`), soft delete on `is_deleted` | `ska-spo-{allstaff,nursinglead}`: `sharepoint`, federated credential, `indexerPermissionOptions` |
| Skillset | split 2,000/200 → custom Web API skill → gateway `/search-embeddings` adapter (contract key + gateway token, ADR-0121), `text-embedding-3-small`; index projections | split + user/group ID projections; no vectors (custom Web API skills aren't supported with ACL ingestion) |
| Indexers | one per container, run by the release | one per site, every 2 h |
| Vectorizer | `customWebApi` → gateway `/search-embeddings` adapter (contract key + gateway token) | none |

`knowledge/settings.json`: API version `2026-08-01-preview` (APIM endpoints and SharePoint ACLs are preview),
`vectorisation` (`gateway` | `none` fallback), embedding auth (`custom_web_api` default, ADR-0121; native `api_key` | `managed_identity`), chunking,
SharePoint switch and values. `ska_knowledge.deploy` uploads changed documents only, applies the definitions,
runs the Blob indexers and checks a keyword count and a vector query.

## 7. Agent — `agent/` (ADR-0103, ADR-0104, ADR-0116)

`ska-staff-knowledge-assistant`: Foundry prompt agent, model `ai-gateway/gpt-5-nano`, one Azure AI Search tool
on `ska-knowledge` (`vector_semantic_hybrid`, top 5; a second on `ska-sharepoint` when enabled). Instructions:
answer only from retrieved documents, cite `[DOC-ID: Title]`, say when nothing is found, refuse clinical
decisions, patient/person lookups, out-of-scope requests and rule changes; no web. Deployed with
azure-ai-projects 2.10.0: new version only when the definition fingerprint changes; endpoint 100 % to that
version with Responses and A2A; agent card with two skills.

## 8. Evaluation and delivery (ADR-0110–ADR-0115)

- Evaluation: answers from the deployed version via the project's Responses API; azure-ai-evaluation
  `evaluate()` with F1 + code evaluators (source cited, key facts, guardrail behaviour). Gates in
  `evaluation/thresholds.json`; smoke (12 + 10) in dev, full (53 + 10) in prod. Permission cases are skipped on
  the agent path until user identity reaches retrieval; `--permission-check` tests trimming at the Search layer
  with persona tokens.
- Pipelines: `ci.yml` (fmt, validate, tflint, tests, checkov baseline, gitleaks, Python tests, dry runs),
  `infra.yml` (`action` plan/apply/destroy; develop → dev, main → prod with approval), `release.yml`
  (after infra or on application changes: outputs → knowledge → agent → evaluation in one deployment job).
  Python signs in with `AzurePipelinesCredential`; jobs run on `mdp-devops-eus2-001` and reach the private
  endpoints through the hub firewall.
- Teardown: run `infra.yml` with `action: destroy`, `allowProtectedDeletes: true` before destroying the gateway
  (platform ADR-0122); the agent and Search objects go with their resources and come back with the next release.

## 9. What is not verified

| Item | Why it matters | First check |
|---|---|---|
| AI Search (Basic) reaching the internal-VNet APIM for embeddings | Integrated vectorisation fails without it | dev knowledge release; fallback `vectorisation: none` |
| Gateway accepting the Search key without a JWT | Contract still requires `jwt_required = true` → 401 | hand-over item 1 |
| Foundry managed agents reaching the internal APIM (template risk R16) | No model calls | first dev evaluation |
| `update_details` (endpoint routing, A2A, agent card) | Release fails if it needs a preview flag | first dev agent release |
| Two Azure AI Search tools on one agent | Needed only with SharePoint on | enable SharePoint in dev |
| Which identity the Search tool uses (account vs project) | Both get read access | first dev evaluation |
| `AzureKeyVault@2` with a landing-zone service connection on the gateway's vault | Keys not readable → plans fail | first dev infra plan |
| SharePoint ACL preview with a federated credential in an Entra Free tenant | Permission-trimmed index | after the platform items |
| Evaluation thresholds | Picked before any real answer | first dev runs; adjust `thresholds.json` |
| Pipelines in Azure DevOps | Definitions and authorisations do not exist | owner setup (hand-over) |
| Q&A and guardrail rows | Machine-checked, not owner-reviewed (ADR-0005) | owner review |

## 10. Cost

Fixed cost is the landing zone's (≈ $190 a month per environment if left on, ≈ $6.50 a day — ai-platform
ADR-0156). This repository adds no fixed-cost resource: Search objects are free on Basic, the semantic ranker
uses its free plan, embeddings and model tokens are metered through the gateway contracts (a full evaluation run
is an estimated 200–250k gpt-5-nano tokens; dev uses the smoke scope).

## 11. Open decisions

None in this repository. Changes other repositories must make are in
[handover-to-platform.md](handover-to-platform.md).
