# ADR-0109: One agent portal app registration per environment, secretless backend

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |

## Context and problem statement

The portal SPA needs sign-in, and its backend needs on-behalf-of tokens for the gateway. Its URLs and managed identity don't exist until the portal is deployed.

## Considered options

- **One app per environment, federated backend credential** (chosen)
- **Separate SPA and API apps**

## Decision outcome

Chosen option: **One app per environment, federated backend credential**.

`app-portal-dev` and `app-portal-prod`: SPA redirect URIs, an exposed `access_as_user` scope for the backend, pre-authorized by the gateway app of the same environment, assignment required. The backend authenticates with a federated credential from its managed identity (no secret). Redirect URIs and the backend identity are added by PR once the portal is deployed.

### Consequences

- Good: No client secrets; fewest app registrations.
- Bad: Two-step setup (identity first, URIs after the portal exists).
