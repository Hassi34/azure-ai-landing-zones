# ADR-0032: Resolve policy conflicts with narrow exemptions managed as code

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0075: Time-boxed exemptions expire after 90 days](ADR-0075-time-boxed-exemptions-expire-after-90-days.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0004: APIM Developer (internal) in dev, StandardV2 with private endpoint in prod](../../../zava-ai-platform/docs/adr/ADR-0004-apim-developer-internal-in-dev-standardv2-with-private-endpo.md)<br>[ai-platform ADR-0005: Usage pipeline on Logic App Workflow Standard with a policy exemption](../../../zava-ai-platform/docs/adr/ADR-0005-usage-pipeline-on-logic-app-workflow-standard-with-a-policy.md) |

## Context and problem statement

Known conflicts: ALZ `Deny-Apim-Sku-Vnet` blocks APIM StandardV2/PremiumV2 with no parameter fix;
`Deny-Storage-Shared-Key` blocks the Logic App Workflow Standard usage pipeline; MCSB's "APIM backends
should be authenticated" is a false positive if raised to Deny.

## Considered options

- **Exemptions as code** (chosen) — resource-scoped Terraform exemptions with category, justification, owner, expiry; reviewed by PR
- **Avoid exemptions** — only designs that need none
- **Change the policy** — override archetype parameters/assignments

## Decision outcome

Chosen option: **Exemptions as code**.

Every exemption is a Terraform resource with the narrowest scope possible, an exemption category
(Mitigated or Waiver), a justification, an owner and an expiry date. Exemptions are proposed by the
consuming layer and approved through a PR to this repository.

### Consequences

- Good: Conflicts are visible, reviewable and expire.
- Bad: Exemptions on resources that don't exist yet must be scoped to the resource group.
