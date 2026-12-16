# ADR-0007: Simulate separate teams; assume a greenfield, cloud-only hospital

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0053: Full RBAC persona model with ALZ custom roles](ADR-0053-full-rbac-persona-model-with-alz-custom-roles.md) |

## Context and problem statement

A hospital typically has on-prem networks, Active Directory, an EHR and separate IT teams. Each
simulated reality adds cost and effort. The hospital's current Azure state is unknown.

## Considered options

- **Separate teams/RBAC** (chosen) — design RBAC for platform, network, security, AI platform and app teams
- **On-prem network** — simulated on-prem site over site-to-site VPN
- **On-prem AD + sync** — AD DS synced to Entra ID
- **EHR integration** — mock EHR/FHIR endpoints
- **Assume greenfield** (chosen) — nothing exists in Azure; design from tenant level up

## Decision outcome

Chosen option: **Separate teams/RBAC + Assume greenfield**.

Zava is a greenfield Azure estate. Identities are cloud-only, there is no simulated on-prem
network and no EHR integration. RBAC is designed as if separate platform, network, security, AI platform
and application teams existed, even though one person fills all roles.

### Consequences

- Good: Lower cost and effort; RBAC model is realistic and reusable.
- Bad: Hybrid connectivity, AD DS and EHR integration patterns are not exercised.
