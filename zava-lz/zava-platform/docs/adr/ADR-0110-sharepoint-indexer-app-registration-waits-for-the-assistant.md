# ADR-0110: SharePoint indexer app registration waits for the assistant build

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |

## Context and problem statement

The indexer needs Graph application permissions that only an administrator can consent, and its credential type depends on the indexer configuration.

## Considered options

- **Create with the assistant** (chosen)
- **Create now**

## Decision outcome

Chosen option: **Create with the assistant**.

The SharePoint indexer app registration is added to the identity stack when the staff knowledge assistant is built; its Graph permissions are consented by an administrator then.

### Consequences

- Good: No unused privileged app in the tenant.
- Bad: One more identity change later.
