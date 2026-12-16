# ADR-0187: API Center catalogue readers and a requiredRoles property for agents

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — gateway (apic module, platform stack) |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | portal ADR-0103: the portal lists agents from API Center filtered by app role<br>[ai-platform ADR-0106: API Center Free in East US](ADR-0106-api-center-free-in-east-us.md) |

## Context and problem statement

The agent portal backend reads the API Center catalogue through Azure Resource Manager and shows each user only
the agents their gateway app roles allow.

## Decision outcome

- The apic module takes `reader_principal_ids` (name → object ID) and grants **Reader** on the API Center
  service; the platform stack exposes it as `api_center_reader_principal_ids`, filled with the portal backend's
  identity after its first apply.
- `apic-metadata.json` gains the `requiredRoles` custom property (array of app role names) on APIs; empty means
  Agent.Invoke.

### Consequences

- Good: the portal needs no write rights and no Graph rights to build its agent list.
- Open: registering agents as API kind `a2a` and writing `requiredRoles` from the registration module are
  still to do when the first agent is published (portal hand-over §5.3).
