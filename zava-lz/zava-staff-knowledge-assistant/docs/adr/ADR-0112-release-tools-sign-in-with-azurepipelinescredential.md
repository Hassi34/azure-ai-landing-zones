# ADR-0112: Release tools sign in with AzurePipelinesCredential

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0115: Workload identity federation](../../../zava-platform/docs/adr/ADR-0115-terraform-signs-in-with-workload-identity-federation-and-id.md)<br>[platform ADR-0254: Each landing zone gets state, identities, service connections](../../../zava-platform/docs/adr/ADR-0254-each-landing-zone-gets-state-identities-service-connections.md) |

## Context and problem statement

Python steps need Azure tokens as the vended apply identity. Azure DevOps tasks that take a service connection need its name at compile time, and the shared templates sign Terraform in with OIDC through the service connection ID from the variable group.

## Considered options

- **`azure-identity` `AzurePipelinesCredential` with the service connection ID and `System.AccessToken`** (chosen)
- `AzureCLI@2` task wrapping each script
- Client secret in a variable group

## Decision outcome

Chosen option: **`azure-identity` `AzurePipelinesCredential` with the service connection ID and `System.AccessToken`**.

- Steps set `SKA_TENANT_ID`, `SKA_CLIENT_ID` (`APPLY_CLIENT_ID`), `SKA_SERVICE_CONNECTION_ID` (`APPLY_SERVICE_CONNECTION_ID`) and `SYSTEM_ACCESSTOKEN`; `ska_common.auth` uses them, and `DefaultAzureCredential` elsewhere. A half-set environment fails loudly.

### Consequences

- Good: Same federation as Terraform (platform ADR-0115); no secret; no compile-time service connection name.
- Bad: The pipeline must be authorised for the apply service connection (bootstrap/vending authorisations).
