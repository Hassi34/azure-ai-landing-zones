# ADR-0101: Release identity data-plane roles granted by the infra root

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — infra |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0159: Role assignments made by the template](../../../zava-ai-platform/docs/adr/ADR-0159-role-assignments-made-by-the-agent-landing-zone-template.md)<br>[platform ADR-0254: Each landing zone gets state, identities, service connections](../../../zava-platform/docs/adr/ADR-0254-each-landing-zone-gets-state-identities-service-connections.md)<br>[platform ADR-0123: Cross-landing-zone access granted by vending](../../../zava-platform/docs/adr/ADR-0123-cross-landing-zone-access-granted-by-vending.md) |

## Context and problem statement

The release jobs upload documents, define AI Search objects, create agent versions and call the agent. The vended apply identity has Contributor and a conditioned RBAC Administrator role, but Contributor carries no data actions. Plans run as the plan identity, so the signed-in principal at plan time is the wrong one to grant.

## Considered options

- **Infra root grants named data-plane roles to the vended apply identity, found by its deterministic name** (chosen)
- Grant from the signed-in client config
- Ask vending to grant data-plane roles
- Use the Foundry project identity for the release jobs

## Decision outcome

Chosen option: **Infra root grants named data-plane roles to the vended apply identity, found by its deterministic name**.

- `infra/main.access.tf` reads `id-ska-apply-<env>-eus2-001` in `rg-tfstate-ska-<env>-eus2-001` and grants: Storage Blob Data Contributor (document storage), Search Service Contributor and Search Index Data Reader (Search), Azure AI User (Foundry project).
- It also grants Search Index Data Reader on Search to the Foundry **account** identity: Microsoft Learn documents the keyless Azure AI Search tool connection as using it (the template already grants the project identity). The account principal is read with an AzAPI data source after the template's resources exist; the template should output it (hand-over).
- None of these roles is excluded by vending's RBAC Administrator condition (Owner, User Access Administrator, RBAC Administrator).

### Consequences

- Good: Least privilege at resource scope; the same identity that applies the infrastructure releases the application.
- Good: Mock-tested role set (tests/infra.tftest.hcl).
- Bad: Which identity the Search tool really uses is unverified until the first dev deployment; one role may be redundant.
- Bad: The account principal is unknown at plan time, so plans always show it as computed.
