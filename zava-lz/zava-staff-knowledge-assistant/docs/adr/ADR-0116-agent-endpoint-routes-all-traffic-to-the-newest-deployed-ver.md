# ADR-0116: Agent endpoint routes all traffic to the newest deployed version; rollback by redeploying

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — agent |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ska ADR-0001: Staff knowledge assistant as the first workload, in Corp-PHI](ADR-0001-staff-knowledge-assistant-as-the-first-workload-in-corp-phi.md) |

## Context and problem statement

Foundry agents keep every version; the agent endpoint chooses which one serves traffic. The portal and the gateway (A2A) call the endpoint.

## Considered options

- **100 % to the version the release deployed; rollback = release an earlier commit** (chosen)
- Draft versions promoted after evaluation
- Canary split (for example 90/10)

## Decision outcome

Chosen option: **100 % to the version the release deployed; rollback = release an earlier commit**.

- After `create_version`, the endpoint's version selector sends 100 % to that version; Responses and A2A protocols are enabled and the agent card (two skills) is published.
- Evaluation runs right after, against the same version. A failed evaluation fails the release; rolling back is re-running the release on the previous commit, which recreates the earlier definition as a new version.

### Consequences

- Good: Simple; the deployed version is always the one in Git.
- Bad: A bad version serves traffic until the evaluation fails and someone rolls back (acceptable for a lab; prod has the approval gate before deploy).
- Bad: Draft-then-promote is the better pattern once the service's promotion flow is verified.
