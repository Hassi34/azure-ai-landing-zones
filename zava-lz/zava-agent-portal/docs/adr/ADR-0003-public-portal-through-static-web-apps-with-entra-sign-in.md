# ADR-0003: Public portal through Static Web Apps with Entra sign-in

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-agent-portal — agent portal |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0041: Internal-only workloads, except the public agent portal](../../../zava-platform/docs/adr/ADR-0041-internal-only-workloads-except-the-public-agent-portal.md) |

## Context and problem statement

Workloads are internal-only, but users need to reach the portal. Front Door Premium (~$330/mo base) is a large share of the budget.

## Considered options

- **Make it public + Entra** (chosen)
- **SWA built-in + Entra** (chosen) — public SWA endpoint, Entra-only sign-in; Front Door documented
- **Front Door Premium + WAF**
- **App Gateway WAF v2**

## Decision outcome

Chosen option: **Make it public + Entra + SWA built-in + Entra**.

The portal is reachable from the internet on the Static Web Apps endpoint, with Entra ID as the only identity provider. Front Door Premium with WAF is the documented hospital design.

### Consequences

- Good: Users reach agents from anywhere without VPN; low cost.
- Bad: No WAF in the lab; the only public application endpoint.

## Lab and production profiles

Lab: SWA built-in endpoint + Entra. Production: Front Door Premium + WAF with Private Link origins.
