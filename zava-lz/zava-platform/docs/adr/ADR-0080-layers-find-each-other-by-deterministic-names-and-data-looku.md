# ADR-0080: Layers find each other by deterministic names and data lookups

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-40 (open decisions in docs/architecture.md) |

## Context and problem statement

Other layers need platform values (firewall IP, hub VNet, IP pools, AMPLS, workspaces, app registrations).

## Considered options

- **Names + data lookups** (chosen)
- **Remote state reads**
- **Central config store**
- **Copied into tfvars**

## Decision outcome

Chosen option: **Names + data lookups**.

Every resource another layer needs has a deterministic name from the shared naming module. Consumers look it up with Terraform data sources. No `terraform_remote_state`, no shared config store; only values that can't be looked up by name are passed as tfvars.

### Consequences

- Good: No cross-layer state access; matches the gateway's existing pattern.
- Bad: Renaming a shared resource breaks consumers; consumers' plan identities need Reader where they look things up.
