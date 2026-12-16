# ADR-0123: Rights outside a landing zone's subscription are declared in its definition and granted by vending

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — vending / platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Amends | [platform ADR-0258: Rights of landing-zone pipeline identities and groups](ADR-0258-rights-of-landing-zone-pipeline-identities-and-groups.md) |
| Related | [platform ADR-0046: Hub Azure Monitor Private Link Scope with private ingestion](ADR-0046-hub-azure-monitor-private-link-scope-with-private-ingestion.md)<br>[platform ADR-0103: Platform grants vending scoped rights on landing-zone management groups](ADR-0103-platform-grants-vending-scoped-rights-on-landing-zone-manage.md)<br>[platform ADR-0206: Vending's rights: landing-zone owner role, hub peering role, IP pool roles](ADR-0206-vending-s-rights-landing-zone-owner-role-hub-peering-role-ip.md)<br>ai-platform ADR-0151, ADR-0158: the agent landing zone finds the AI trace workspace and AMPLS by name |

## Context and problem statement

The gateway and the agent landing zones need rights outside their own subscription, and nothing granted
them. Their apply identities must add Application Insights and workspaces to the hub AMPLS in
`sub-platform`. The agent landing zone's apply identity must link its Application Insights to the gateway's
AI trace workspace in `sub-aigw-<env>`. Their plan identities must read those resources. Plain Reader on
the landing zone's own subscription fails once resources exist, because Terraform's refresh calls list
actions (storage keys, Cosmos DB keys, APIM secrets). Those identities are created by vending, which runs
after connectivity.

## Considered options

- **The definition declares `access`; vending grants it, under delegations from platform** (chosen)
- **Connectivity grants landing-zone identities directly** — it runs before vending creates them and has no
  Graph rights to find them
- **Built-in Monitoring Contributor on the AMPLS** — `privateLinkScopes/*` would let a landing zone delete
  the hub scope

## Decision outcome

Chosen option: **Declared in the definition, granted by vending**.

- Definition key `access` (optional): `hub_ampls: true` gives apply the custom role "Zava AMPLS Scoped
  Resource Contributor" (scope read, scoped resources read/write/delete) and plan Reader on
  `ampls-hub-eus2-001`. `trace_workspace: <workload>` gives apply Log Analytics Reader and plan Reader on that
  workload's workload resource group for the same environment (the AI trace workspace lives there).
  Committed: gateway dev/prod `hub_ampls`; ska dev/prod `hub_ampls` + `trace_workspace: aigw`; canary
  `hub_ampls`.
- Connectivity defines the AMPLS role and gives each vending apply identity Role Based Access Control
  Administrator on the AMPLS, conditioned to assigning only that role and Reader. The landing-zone owner role
  (ADR-0206) already lets vending assign roles in the gateway's subscriptions.
- Governance defines "Zava Landing Zone Plan Reader" at each tree's root: `*/read` plus the list
  actions Terraform's refresh needs (APIM, App Configuration, Cognitive Services, ACR, Cosmos DB, Event Hub,
  Log Analytics, Search, Storage, Web) and blob read. Vending gives it to every landing-zone plan identity
  on its subscription instead of Reader (amends ADR-0258).
- Custom-role GUIDs are fixed in `platform/names`, so vending assigns them by ID without a lookup.

### Consequences

- Good: Each grant is created next to the identity it is for, in the same apply, and is visible in the
  definition file.
- Good: Vending can't widen its own rights: the AMPLS delegation is limited to two roles.
- Bad: Plan identities can read keys and secrets of their own landing zone. Terraform's refresh needs that,
  and the upstream gateway's plan role did the same.
- Bad: The ska identities can read the gateway's whole workload resource group, not only the trace
  workspace; the workspace doesn't exist when vending runs.
- Unverified: whether Log Analytics Reader is enough to link workspace-based Application Insights across
  subscriptions — check at the first dev apply.
