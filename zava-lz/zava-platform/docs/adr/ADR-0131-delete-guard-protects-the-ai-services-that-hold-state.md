# ADR-0131: Delete guard protects the AI services that hold state

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Amends | [platform ADR-0018: PR quality gates: lint, validate, test, drift and delete guard](ADR-0018-pr-quality-gates-lint-validate-test-drift-and-delete-guard.md) |
| Related | [platform ADR-0122: Build the whole lab, then tear down the cost layers within a day](ADR-0122-build-the-whole-lab-then-tear-down-the-cost-layers-within-a-day.md)<br>ai-platform ADR-0180: gateway pipeline deploys one environment per run |

## Context and problem statement

`pipelines/scripts/delete_guard.py` fails a plan that deletes or replaces resource groups, storage
accounts, Key Vaults, Log Analytics workspaces, virtual networks, managed identities and Entra / Azure
DevOps objects. The AI gateway and agent landing zones add services that hold data or take long to
rebuild (APIM 30–45 minutes; Foundry with its model deployments; Cosmos DB usage data; Event Hub).
Upstream's gateway CI blocked them with no override.

## Considered options

- **Add them to the shared guard** (chosen)
- **A second guard in the AI platform repository** — two lists and an extra step per plan

## Decision outcome

Chosen option: **Add them to the shared guard**: `azurerm_api_management`, `azurerm_cognitive_account`,
`azurerm_cosmosdb_account`, `azurerm_eventhub_namespace`, `azurerm_app_service_environment_v3`, and for
AzAPI resources `Microsoft.ApiManagement/service`, `Microsoft.CognitiveServices/accounts`,
`Microsoft.DocumentDB/databaseAccounts`, `Microsoft.EventHub/namespaces`, `Microsoft.Web/hostingEnvironments`
(exact type match, so child resources such as APIs and deployments don't count). The manual
`allowProtectedDeletes` run parameter still turns a failure into a warning.

### Consequences

- Good: An accidental replace of APIM, Foundry, Cosmos DB or Event Hub stops at the plan, before approval,
  in every pipeline that uses the stage template.
- Bad: A lab teardown run needs `allowProtectedDeletes: true`, as it already does for Key Vaults and
  workspaces.
