# ADR-0030: Fork keeps network, app-hosting, platform, gateway-config, llm-backend-onboarding, access-contracts

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Resolves | OD-27 (open decisions in docs/architecture.md) |
| Amends | [ai-platform ADR-0001: Fork the upstream AI gateway landing zone at a pinned release](ADR-0001-fork-the-upstream-ai-gateway-landing-zone-at-a-pinned-releas.md) |

## Context and problem statement

Upstream bootstrap and identity stacks overlap with our bootstrap and identity stack.

## Considered options

- **Drop bootstrap+identity, keep ASE** (chosen)
- **Drop bootstrap, identity, ASE**
- **Keep all stacks**

## Decision outcome

Chosen option: **Drop bootstrap+identity, keep ASE**.

`bootstrap` and `identity` stacks are removed from the fork. `app-hosting` (App Service Environment) is kept but off in the lab profile; it is used by the production profile. All other stacks are kept.

### Consequences

- Good: Production ASE design stays real code.
- Bad: ASE code is untested in the lab.
