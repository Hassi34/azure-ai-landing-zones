# ADR-0258: Rights of landing-zone pipeline identities and groups

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0123: Rights outside a landing zone's subscription are declared in its definition and granted by vending](ADR-0123-cross-landing-zone-access-granted-by-vending.md) |
| Date | 2026-11-16 |
| Scope | zava-platform — vending |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0013: Plan and apply identities per layer and environment](ADR-0013-plan-and-apply-identities-per-layer-and-environment.md)<br>[platform ADR-0053: Full RBAC persona model with ALZ custom roles](ADR-0053-full-rbac-persona-model-with-alz-custom-roles.md)<br>[platform ADR-0055: Vending creates the spoke VNet, peering and route table](ADR-0055-vending-creates-the-spoke-vnet-peering-and-route-table.md)<br>[platform ADR-0086: Portal subscription gets two spokes: dev from non-prod, prod from prod](ADR-0086-portal-subscription-gets-two-spokes-dev-from-non-prod-prod-f.md) |

## Context and problem statement

ADR-0013 gives each layer a plan identity (read) and an apply identity (only what it needs). Landing-zone stacks create role assignments for their own managed identities, and the portal hosts dev and prod in one subscription (ADR-0086).

## Considered options

- **Contributor + constrained RBAC Administrator on the environment's scope** (chosen)
- **Owner on the subscription**
- **Contributor only** — stacks couldn't assign roles to their managed identities

## Decision outcome

Chosen option: **Contributor + constrained RBAC Administrator on the environment's scope**.

- plan: Reader on the subscription; Storage Blob Data Reader on its state container.
- apply: Contributor and Role Based Access Control Administrator — with Microsoft's condition that blocks
  granting or removing Owner, User Access Administrator and RBAC Administrator — on its environment's scope;
  Network Contributor on its spoke resource group; Storage Blob Data Contributor on its state container.
  The environment's scope is the subscription when it hosts one environment, and the environment's
  workload resource group in a shared subscription (portal), where apply also gets Reader on the subscription.
- Groups: a definition's top-level `role_assignments` apply to the subscription, an environment's to the
  environment's scope. Committed: AI-Platform-Ops Contributor in gateway dev, Reader in prod;
  App-ska-Owners and App-ska-Devs Contributor in ska dev, App-ska-Owners Reader in prod; portal
  AI-Platform-Ops Reader on the subscription + Contributor on the dev resource group; canary
  Platform-Contributors Contributor. Persona roles at management-group scope come from `platform/`.

### Consequences

- Good: Stacks can deploy and wire managed identities without being able to escalate; portal dev can't touch prod.
- Bad: With Contributor on the subscription a single-environment landing zone could still change its spoke; ADR-0055's protection relies on review.
- Bad: Graph permissions a landing zone needs (e.g. the gateway reading its app registration) are not granted by vending.
