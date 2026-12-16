# ADR-0108: One AI gateway app registration per environment

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |

## Context and problem statement

The upstream gateway's identity stack creates one app registration per environment as the token audience with app roles.

## Considered options

- **One per environment** (chosen)
- **One shared app**

## Decision outcome

Chosen option: **One per environment**.

`app-aigw-dev` and `app-aigw-prod`: app roles `Model.Invoke`, `MCP.Invoke`, `Agent.Invoke` (for users and applications), delegated scope `access_as_user` (portal on-behalf-of), v2 access tokens, identifier URI `api://<client-id>`, assignment required on the service principal, no secrets.

### Consequences

- Good: A dev token can't call prod; matches upstream.
- Bad: Two apps to keep in sync.
