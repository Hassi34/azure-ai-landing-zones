# ADR-0115: Terraform signs in with workload identity federation and ID-token refresh

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |

## Context and problem statement

Azure DevOps ID tokens live about 5 minutes; long applies need refresh. Microsoft documents environment variables that make the providers and the backend request fresh tokens from the pipeline.

## Considered options

- **Environment-variable OIDC with refresh** (chosen)
- **AzureCLI task wrapping Terraform**
- **Terraform task v5**

## Decision outcome

Chosen option: **Environment-variable OIDC with refresh**.

Steps set `ARM_USE_OIDC`, `ARM_CLIENT_ID`, `ARM_TENANT_ID`, `ARM_SUBSCRIPTION_ID`, `ARM_OIDC_AZURE_SERVICE_CONNECTION_ID` and `ARM_ADO_PIPELINE_SERVICE_CONNECTION_ID` (the service connection ID) and `ARM_OIDC_REQUEST_TOKEN=$(System.AccessToken)`. The plan stage uses the plan identity, the apply stage the apply identity. Bootstrap authorizes each pipeline for exactly its service connections.

### Consequences

- Good: No secrets, no extension, works for azurerm, azapi, azuread and the backend.
- Bad: Pipelines must be explicitly authorized for their service connections.
