# ADR-0159: Role assignments made by the agent landing zone template

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | ai-platform ADR-0022: OBO for PHI, managed identity otherwise<br>ai-platform ADR-0032: Foundry-provisioned agent identities<br>platform ADR-0112: app role assignments in identity/assignments |

## Context and problem statement

Agent Service standard setup needs data-plane roles for the project identity; other identities need narrow access.

## Considered options

- **Least-privilege grants per identity inside the template; Entra app roles outside** (chosen)
- **Contributor on the resource group**

## Decision outcome

Chosen option: **Least-privilege grants per identity inside the template; Entra app roles outside**.

| Identity | Scope | Roles |
|---|---|---|
| Each project | Cosmos DB | Cosmos DB Operator; Cosmos DB Built-in Data Contributor on `dbs/enterprise_memory` (after the capability host) |
| Each project | Agent storage | Storage Blob Data Contributor; Storage Blob Data Owner limited by ABAC to `<workspace-id>*-azureml-agent` containers (after the capability host) |
| Each project | AI Search | Search Index Data Contributor, Search Service Contributor |
| Each project | documents, ACR, App Configuration, Key Vault, App Insights | Storage Blob Data Reader, AcrPull, App Configuration Data Reader, Key Vault Secrets User, Monitoring Metrics Publisher |
| AI Search | documents | Storage Blob Data Reader (indexers) |
| Workload identity (Container Apps on) | ACR, App Configuration, Key Vault, App Insights, Durable Task Scheduler | AcrPull, App Configuration Data Reader, Key Vault Secrets User, Monitoring Metrics Publisher, Durable Task Data Contributor |

Entra app role assignments on `app-aigw-<env>` (projects → `Model.Invoke`; the Search identity for its
embeddings contract) are made in `zava-platform/identity/assignments`; the module outputs the principal IDs.
OBO access to PHI sources is application logic, not a role assignment.

### Consequences

- Good: Agents and indexers get exactly the data they need.
- Bad: The apply identity needs Role Based Access Control Administrator on the workload resource group.
