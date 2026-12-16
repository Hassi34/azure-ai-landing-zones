# ADR-0219: Hub AMPLS endpoint manages its own DNS; private-endpoint module defaults to policy DNS

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0046: Hub Azure Monitor Private Link Scope with private ingestion](ADR-0046-hub-azure-monitor-private-link-scope-with-private-ingestion.md)<br>[platform ADR-0071: AMPLS ingestion Open first, then PrivateOnly; query Open](ADR-0071-ampls-ingestion-open-first-then-privateonly-query-open.md)<br>[platform ADR-0088: Shared modules: naming, tags, private-endpoint, subnet-baseline, budget](ADR-0088-shared-modules-naming-tags-private-endpoint-subnet-baseline.md) |

## Context and problem statement

The hub is outside the DNS policy scope (Platform), and Terraform must not fight policy-written zone groups in landing zones.

## Considered options

- **Module with both modes**
- **Two modules**

## Decision outcome

Chosen option: **Module with both modes**.

`modules/private-endpoint`: without zone IDs the endpoint ignores its zone group (written by policy); with zone IDs it manages a `deployedByPolicy` zone group. The hub AMPLS (`ampls-hub-eus2-001`, ingestion and query Open) uses the second mode with the five Azure Monitor zones and links the central workspace.

### Consequences

- Good: One endpoint shape for every repository.
- Bad: Landing zones must not pass zone IDs, or policy and Terraform both manage the group.
