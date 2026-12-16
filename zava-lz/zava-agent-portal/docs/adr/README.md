# Architecture decision records — zava-agent-portal

Format: MADR-style. Status values: Proposed, Accepted, Superseded. An accepted ADR is not edited in substance; a new ADR amends or supersedes it. Numbers follow the order decisions were made.

Organisation-wide decisions that also apply here are in [zava-platform/docs/adr](../../../zava-platform/docs/adr/README.md).

| ADR | Title | Area | Status |
|---|---|---|---|
| [0001](ADR-0001-one-shared-agent-portal-owned-by-the-ai-platform-team.md) | One shared agent portal, owned by the AI platform team | agent portal | Accepted |
| [0002](ADR-0002-static-web-apps-for-the-spa-with-a-backend-api.md) | Static Web Apps for the SPA with a backend API | agent portal | Accepted (amended) |
| [0003](ADR-0003-public-portal-through-static-web-apps-with-entra-sign-in.md) | Public portal through Static Web Apps with Entra sign-in | agent portal | Accepted |
| [0004](ADR-0004-portal-in-its-own-online-landing-zone-subscription.md) | Portal in its own Online landing zone subscription | agent portal | Accepted (amended) |
| [0005](ADR-0005-portal-sign-in-limited-to-a-group-agents-shown-by-app-role.md) | Portal sign-in limited to a group; agents shown by app role | agent portal | Accepted (amended) |
| [0006](ADR-0006-portal-calls-agents-through-the-ai-gateway-with-the-user-s-t.md) | Portal calls agents through the AI gateway with the user's token | agent portal | Accepted |
| [0007](ADR-0007-portal-backend-in-container-apps-inside-a-vended-portal-spok.md) | Portal backend in Container Apps inside a vended portal spoke | agent portal | Accepted (amended) |
| [0008](ADR-0008-portal-dev-and-prod-in-separate-resource-groups.md) | Portal dev and prod in separate resource groups | agent portal | Accepted |
| [0009](ADR-0009-cosmos-db-serverless-for-the-portal-s-conversation-index.md) | Cosmos DB serverless for the portal's conversation index | agent portal | Accepted |
| [0010](ADR-0010-react-typescript-spa-with-a-python-fastapi-backend.md) | React + TypeScript SPA with a Python FastAPI backend | agent portal | Accepted |
| [0011](ADR-0011-portal-discovers-agents-from-the-api-center-catalogue.md) | Portal discovers agents from the API Center catalogue | agent portal | Accepted |
| [0100](ADR-0100-repository-layout-app-infra-and-pipelines-platform-modules-b.md) | Repository layout: app, infra and pipelines; platform modules by relative path | repository | Accepted |
| [0101](ADR-0101-backend-ingress-restricted-by-the-static-web-apps-linked-bac.md) | Backend ingress restricted by the Static Web Apps linked backend | network | Accepted |
| [0102](ADR-0102-agent-calls-are-a2a-v1-0-tasks-the-spa-polls-past-the-45-sec.md) | Agent calls are A2A v1.0 tasks the SPA polls past the 45-second proxy limit | agents | Accepted |
| [0103](ADR-0103-agent-list-from-api-center-filtered-by-the-user-s-gateway-ap.md) | Agent list from API Center filtered by the user's gateway app roles | agents | Accepted |
| [0104](ADR-0104-secretless-on-behalf-of-with-the-backend-s-managed-identity-.md) | Secretless on-behalf-of with the backend's managed identity as federated credential | identity | Accepted |
| [0105](ADR-0105-contract-key-read-at-run-time-from-the-gateway-key-vault.md) | Contract key read at run time from the gateway Key Vault | identity | Accepted |
| [0106](ADR-0106-conversation-index-holds-metadata-only-transcripts-stay-with.md) | Conversation index holds metadata only; transcripts stay with the agent | data | Accepted |
| [0107](ADR-0107-cosmos-db-serverless-account-settings-for-the-conversation-i.md) | Cosmos DB serverless account settings for the conversation index | data | Accepted |
| [0108](ADR-0108-container-apps-on-the-consumption-workload-profile-scale-to-.md) | Container Apps on the Consumption workload profile, scale to zero | hosting | Accepted |
| [0109](ADR-0109-container-registry-basic-per-environment-with-managed-identi.md) | Container registry: Basic per environment with managed identity pull | hosting | Accepted |
| [0110](ADR-0110-application-insights-on-the-ai-trace-workspace-through-the-h.md) | Application Insights on the AI trace workspace through the hub AMPLS | monitoring | Accepted |
| [0111](ADR-0111-gateway-platform-and-entra-resources-found-by-deterministic-.md) | Gateway, platform and Entra resources found by deterministic name | infrastructure | Accepted |
| [0112](ADR-0112-plain-azurerm-and-azapi-resources-with-the-platform-s-module.md) | Plain azurerm and AzAPI resources with the platform's modules | infrastructure | Accepted |
| [0113](ADR-0113-spa-msal-redirect-sign-in-runtime-config-json-and-a-locked-d.md) | SPA: MSAL redirect sign-in, runtime config.json and a locked-down Static Web App | frontend | Accepted |
| [0114](ADR-0114-portal-pipeline-one-environment-per-run-with-infra-build-and.md) | Portal pipeline: one environment per run with infra, build and deploy stages | pipelines | Accepted |
| [0115](ADR-0115-build-once-image-and-spa-artifacts-deployed-with-the-apply-s.md) | Build once: image and SPA artifacts deployed with the apply service connection | pipelines | Accepted |
| [0116](ADR-0116-repository-ci-checkov-baseline-gitleaks-tflint-and-every-tes.md) | Repository CI: checkov baseline, gitleaks, tflint and every test suite | pipelines | Accepted |
| [0117](ADR-0117-subnet-layout-and-nsg-rules-in-the-portal-spoke.md) | Subnet layout and NSG rules in the portal spoke | network | Accepted |
| [0118](ADR-0118-backend-runtime-python-3-13-fastapi-and-hashed-pins-at-least.md) | Backend runtime: Python 3.13, FastAPI and hashed pins at least two weeks old | backend | Accepted |
| [0119](ADR-0119-lab-profile-same-skus-in-dev-and-prod-scale-to-zero-producti.md) | Lab profile: same SKUs in dev and prod, scale to zero, production changes documented | cost | Accepted |
