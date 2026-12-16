# ADR-0261: Vending reads groups and Azure DevOps with its plan identity

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — vending |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0097: Platform identities get custom roles at the Tenant Root Group](ADR-0097-platform-identities-get-custom-roles-at-the-tenant-root-grou.md)<br>[platform ADR-0098: Bootstrap grants Microsoft Graph permissions to the identity layer](ADR-0098-bootstrap-grants-microsoft-graph-permissions-to-the-identity.md)<br>[platform ADR-0102: Vending's apply identity is an Azure DevOps project administrator](ADR-0102-vending-s-apply-identity-is-an-azure-devops-project-administ.md)<br>[platform ADR-0103: Platform grants vending scoped rights on landing-zone management groups](ADR-0103-platform-grants-vending-scoped-rights-on-landing-zone-manage.md)<br>[platform ADR-0116: Plan with the plan identity, apply the saved plan in a deployment job](ADR-0116-plan-with-the-plan-identity-apply-the-saved-plan-in-a-deploy.md) |

## Context and problem statement

Vending looks up the persona groups by name (Microsoft Graph) and plans Azure DevOps objects, both with the plan identity (ADR-0116). Bootstrap gives Graph permissions only to the identity layer and puts only vending's apply identities into Azure DevOps.

## Considered options

- **Read rights for plan, nothing new for apply** (chosen)
- **Group object IDs in tfvars** — no Graph, but IDs to keep in sync

## Decision outcome

Chosen option: **Read rights for plan, nothing new for apply**.

- vending plan (canary, prod): Microsoft Graph `Group.Read.All` (application permission); an Azure DevOps
  entitlement in the organization and membership of the project's Readers group.
- vending apply: no Graph permission (the saved plan is applied without new lookups); Azure DevOps Project
  Administrator (ADR-0102).
- Azure: plan keeps Reader at the Tenant Root Group (ADR-0097); apply gets the landing-zone owner role,
  hub peering rights, IPAM Pool User and Network Manager Read from `platform/` (ADR-0103).
Bootstrap adds the two plan-identity grants.

### Consequences

- Good: Least privilege: Graph read only, no Graph write.
- Bad: Two additions in bootstrap before vending's first run.
