# Architecture decision records — zava-ai-platform

Format: MADR-style. Status values: Proposed, Accepted, Superseded. An accepted ADR is not edited in substance; a new ADR amends or supersedes it. Numbers follow the order decisions were made.

Organisation-wide decisions that also apply here are in [zava-platform/docs/adr](../../../zava-platform/docs/adr/README.md).

| ADR | Title | Area | Status |
|---|---|---|---|
| [0001](ADR-0001-fork-the-upstream-ai-gateway-landing-zone-at-a-pinned-releas.md) | Fork the upstream AI gateway landing zone at a pinned release | gateway | Accepted (amended) |
| [0002](ADR-0002-the-ai-gateway-is-the-only-path-to-models.md) | The AI gateway is the only path to models | gateway | Accepted (amended) |
| [0003](ADR-0003-gateway-runs-in-the-ai-platform-management-group-with-dev-an.md) | Gateway runs in the AI platform management group with dev and prod subscriptions | gateway | Accepted |
| [0004](ADR-0004-apim-developer-internal-in-dev-standardv2-with-private-endpo.md) | APIM Developer (internal) in dev, StandardV2 with private endpoint in prod | gateway | Accepted |
| [0005](ADR-0005-usage-pipeline-on-logic-app-workflow-standard-with-a-policy.md) | Usage pipeline on Logic App Workflow Standard with a policy exemption | gateway | Accepted |
| [0006](ADR-0006-azure-openai-models-in-foundry-are-the-only-model-provider.md) | Azure OpenAI models in Foundry are the only model provider | gateway | Accepted |
| [0007](ADR-0007-data-zone-standard-us-model-deployments.md) | Data Zone Standard (US) model deployments | gateway | Accepted |
| [0008](ADR-0008-one-foundry-account-per-environment-in-east-us-2.md) | One Foundry account per environment in East US 2 | gateway | Accepted |
| [0009](ADR-0009-always-anonymise-phi-before-it-reaches-a-model.md) | Always anonymise PHI before it reaches a model | gateway | Accepted (amended) |
| [0010](ADR-0010-keep-anonymised-prompt-response-and-tool-call-traces-for-30.md) | Keep anonymised prompt, response and tool-call traces for 30 days | gateway | Accepted (amended) |
| [0011](ADR-0011-subscription-key-plus-entra-jwt-with-app-roles-for-every-con.md) | Subscription key plus Entra JWT with app roles for every contract | gateway | Accepted |
| [0012](ADR-0012-content-safety-on-every-contract.md) | Content safety on every contract | gateway | Accepted (amended) |
| [0013](ADR-0013-semantic-cache-is-off.md) | Semantic cache is off | gateway | Accepted |
| [0014](ADR-0014-govern-mcp-tools-and-a2a-agents-through-the-gateway-and-api.md) | Govern MCP tools and A2A agents through the gateway and API Center | gateway | Accepted |
| [0015](ADR-0015-use-the-default-azure-api-net-hostname.md) | Use the default azure-api.net hostname | gateway | Accepted |
| [0016](ADR-0016-showback-of-ai-consumption.md) | Showback of AI consumption | gateway | Accepted |
| [0017](ADR-0017-own-generic-agent-landing-zone-template.md) | Own generic agent landing zone template | agent-landing-zone | Accepted |
| [0018](ADR-0018-default-components-of-the-agent-landing-zone-template.md) | Default components of the agent landing zone template | agent-landing-zone | Accepted (amended) |
| [0019](ADR-0019-agents-run-in-foundry-managed-agents-and-hosted-agents.md) | Agents run in Foundry: managed agents and Hosted Agents | agent-landing-zone | Accepted (amended) |
| [0020](ADR-0020-one-foundry-account-per-application-landing-zone.md) | One Foundry account per application landing zone | agent-landing-zone | Accepted |
| [0021](ADR-0021-the-template-creates-subnets-inside-the-vended-spoke-vnet.md) | The template creates subnets inside the vended spoke VNet | agent-landing-zone | Accepted |
| [0022](ADR-0022-user-delegation-obo-for-phi-managed-identity-for-non-sensiti.md) | User delegation (OBO) for PHI; managed identity for non-sensitive data | agent-landing-zone | Accepted |
| [0023](ADR-0023-use-entra-agent-id-where-supported.md) | Use Entra Agent ID where supported | agent-landing-zone | Accepted (amended) |
| [0024](ADR-0024-web-grounding-allowed-only-for-non-phi-agents.md) | Web grounding allowed only for non-PHI agents | agent-landing-zone | Accepted |
| [0025](ADR-0025-private-container-registry-per-landing-zone.md) | Private container registry per landing zone | agent-landing-zone | Accepted |
| [0026](ADR-0026-pre-deploy-evaluations-continuous-evaluation-and-human-in-th.md) | Pre-deploy evaluations, continuous evaluation and human-in-the-loop | agent-landing-zone | Accepted |
| [0027](ADR-0027-ai-trace-workspace-per-environment-in-the-gateway-subscripti.md) | AI trace workspace per environment in the gateway subscriptions | gateway | Accepted |
| [0028](ADR-0028-verify-apim-llm-logging-is-post-anonymisation-with-a-defined.md) | Verify APIM LLM logging is post-anonymisation, with a defined fallback | gateway | Accepted |
| [0029](ADR-0029-how-agents-and-ai-search-reach-gateway-hosted-models.md) | How agents and AI Search reach gateway-hosted models | gateway | Accepted |
| [0030](ADR-0030-fork-keeps-network-app-hosting-platform-gateway-config-llm-b.md) | Fork keeps network, app-hosting, platform, gateway-config, llm-backend-onboarding, access-contracts | gateway | Accepted |
| [0031](ADR-0031-pii-anonymisation-and-content-safety-in-the-llm-api-policies.md) | PII anonymisation and content safety in the LLM API policies | gateway | Accepted |
| [0032](ADR-0032-use-the-agent-identities-foundry-provisions-agent-security-f.md) | Use the agent identities Foundry provisions; agent security features documented | agent-landing-zone | Accepted |
| [0033](ADR-0033-agent-conversations-live-in-the-agent-service-store-no-extra.md) | Agent conversations live in the Agent Service store; no extra conversation Cosmos DB | agent-landing-zone | Accepted |
| [0034](ADR-0034-durable-task-scheduler-and-container-apps-are-an-optional-pa.md) | Durable Task Scheduler and Container Apps are an optional pair | agent-landing-zone | Accepted |
| [0100](ADR-0100-gateway-names-come-from-a-wrapper-over-the-shared-naming-mod.md) | Gateway names come from a wrapper over the shared naming module, with the healthcare tag set | gateway | Accepted |
| [0101](ADR-0101-the-gateway-finds-its-vended-spoke-route-table-and-pipeline.md) | The gateway finds its vended spoke, route table and pipeline identities by name | gateway | Accepted |
| [0102](ADR-0102-phi-safe-gateway-logging-caller-bodies-never-logged-llm-cont.md) | PHI-safe gateway logging: caller bodies never logged, LLM content only in the AI trace workspace | gateway | Accepted |
| [0103](ADR-0103-how-the-llm-api-policies-anonymise-pii-and-run-content-safet.md) | How the LLM API policies anonymise PII and run content safety | gateway | Accepted |
| [0104](ADR-0104-models-gpt-5-nano-and-text-embedding-3-small-data-zone-stand.md) | Models: gpt-5-nano and text-embedding-3-small, Data Zone Standard | gateway | Accepted |
| [0105](ADR-0105-access-contract-rules-enforced-in-code.md) | Access contract rules enforced in code | gateway | Accepted |
| [0106](ADR-0106-api-center-free-in-east-us.md) | API Center Free in East US | gateway | Accepted |
| [0107](ADR-0107-fork-scope-beyond-adr-0030-what-was-removed-and-how-environm.md) | Fork scope beyond ADR-0030: what was removed and how environments are run | gateway | Accepted (amended) |
| [0150](ADR-0150-agent-landing-zone-template-is-a-terraform-module-consumed-b.md) | Agent landing zone template is a Terraform module consumed by prefixed tag | agent-landing-zone | Accepted |
| [0151](ADR-0151-find-the-ai-trace-workspace-and-ampls-by-deterministic-name.md) | Find the AI trace workspace and AMPLS by deterministic name across subscriptions | agent-landing-zone | Accepted |
| [0152](ADR-0152-agent-landing-zone-subnets-inside-the-vended-22-via-subnet-b.md) | Agent landing zone subnets inside the vended /22 via subnet-baseline | agent-landing-zone | Accepted |
| [0153](ADR-0153-foundry-account-and-projects-with-agent-service-standard-set.md) | Foundry account and projects with Agent Service standard setup through AzAPI | agent-landing-zone | Accepted |
| [0154](ADR-0154-landing-zone-owns-the-foundry-connection-to-the-ai-gateway-k.md) | Landing zone owns the Foundry connection to the AI gateway; key as a write-only secret header | agent-landing-zone | Accepted |
| [0155](ADR-0155-private-endpoints-without-dns-zone-groups-public-access-and.md) | Private endpoints without DNS zone groups; public access and local auth off | agent-landing-zone | Accepted |
| [0156](ADR-0156-cheapest-private-capable-skus-and-expected-cost-of-an-agent.md) | Cheapest private-capable SKUs and expected cost of an agent landing zone | agent-landing-zone | Accepted |
| [0157](ADR-0157-optional-components-and-guards-in-the-agent-landing-zone-tem.md) | Optional components and guards in the agent landing zone template | agent-landing-zone | Accepted |
| [0158](ADR-0158-application-insights-bound-to-the-ai-trace-workspace-and-joi.md) | Application Insights bound to the AI trace workspace and joined to the hub AMPLS | agent-landing-zone | Accepted |
| [0159](ADR-0159-role-assignments-made-by-the-agent-landing-zone-template.md) | Role assignments made by the agent landing zone template | agent-landing-zone | Accepted |
| [0160](ADR-0160-separate-storage-accounts-for-agent-service-files-and-knowle.md) | Separate storage accounts for Agent Service files and knowledge documents | agent-landing-zone | Accepted |
| [0161](ADR-0161-acr-tasks-agent-pool-created-at-zero-instances.md) | ACR Tasks agent pool created at zero instances | agent-landing-zone | Accepted |
| [0162](ADR-0162-purge-the-soft-deleted-foundry-account-on-destroy.md) | Purge the soft-deleted Foundry account on destroy | agent-landing-zone | Accepted |
| [0180](ADR-0180-gateway-pipeline-deploys-one-environment-per-run-chosen-by-g.md) | Gateway pipeline deploys one environment per run, chosen by GitFlow branch | pipelines | Accepted |
| [0181](ADR-0181-access-contracts-are-discovered-at-run-time-and-planned-in-o.md) | Access contracts are discovered at run time and planned in one stage pair | pipelines | Accepted |
| [0182](ADR-0182-gateway-pipelines-check-out-three-repositories-side-by-side.md) | Gateway pipelines check out three repositories side by side | pipelines | Accepted |
| [0183](ADR-0183-repository-ci-runs-the-gateway-s-own-checks-with-the-shared-.md) | Repository CI runs the gateway's own checks with the shared install step | pipelines | Accepted |
| [0184](ADR-0184-checkov-baseline-and-gitleaks-allowlist-at-the-repository-ro.md) | checkov baseline and gitleaks allowlist at the repository root | pipelines | Accepted |
| [0185](ADR-0185-nightly-gateway-drift-check-per-environment-skipping-torn-do.md) | Nightly gateway drift check per environment, skipping torn-down states | pipelines | Accepted |
| [0186](ADR-0186-per-contract-secret-readers.md) | Readers of a contract's secrets get access to those secrets only | gateway (access-contract module, access-contracts stack) | Accepted |
| [0187](ADR-0187-api-center-catalogue-readers-and-required-roles.md) | API Center catalogue readers and a requiredRoles property for agents | gateway (apic module, platform stack) | Accepted |
| [0188](ADR-0188-search-embeddings-adapter-api.md) | Search embeddings adapter API | gateway (llm-backend-onboarding stack) | Accepted |
