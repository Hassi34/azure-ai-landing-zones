# ADR-0161: ACR Tasks agent pool created at zero instances

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | ai-platform ADR-0025: private registry and ACR Tasks pool<br>platform ADR-0057: image scanning |

## Context and problem statement

Images must be built inside the network; a dedicated agent pool is billed per running instance.

## Considered options

- **Pool at 0 instances, scaled by the build pipeline, count ignored by Terraform** (chosen)
- **Pool always at 1 instance**
- **No pool**

## Decision outcome

Chosen option: **Pool at 0 instances, scaled by the build pipeline, count ignored by Terraform**.

`agentPools@2025-03-01-preview` (S1, Linux) in the `acr` /27. Terraform creates it with `instance_count`
(default 0) and ignores later count changes; the image pipeline scales it to 1 before `az acr build
--agent-pool` and back to 0 afterwards.

### Consequences

- Good: No idle cost; builds stay private.
- Bad: Builds wait for the pool to scale; whether count 0 is accepted at runtime is verified only at the first dev apply.
