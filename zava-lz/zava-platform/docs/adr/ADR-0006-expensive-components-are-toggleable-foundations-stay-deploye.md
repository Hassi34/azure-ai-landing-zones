# ADR-0006: Expensive components are toggleable; foundations stay deployed

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0059: Lab toggles are enable_* variables applied by a lab on/off pipeline](ADR-0059-lab-toggles-are-enable-variables-applied-by-a-lab-on-off-pip.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0005: Monthly cost envelope of $300–$1,000](ADR-0005-monthly-cost-envelope-of-300-1-000.md) |

## Context and problem statement

Within the cost envelope, running every component permanently is not possible. APIM takes 45–90
minutes to create, and soft-deleted APIM, Key Vault and Foundry names must be purged or recovered.

## Considered options

- **Toggleable** (chosen) — costly components have an on/off switch in the lab profile; production keeps them on
- **Always on** — cheaper SKUs, everything running

## Decision outcome

Chosen option: **Toggleable**.

Management groups, policy, identity, private DNS zones, Terraform state and logging stay deployed.
Costly components (firewall, APIM, Bastion and jumpbox, VPN/other gateways, Logic App plan and similar)
have explicit enable switches in the lab profile and can be destroyed and recreated by pipeline.

### Consequences

- Good: Lab cost scales with use.
- Bad: Every dependent component must tolerate its dependency being absent (for example routes to a firewall that is off).
- Bad: Recreation time (APIM up to 90 min) slows lab sessions.

## Open follow-ups (not decided here)

- Resolved: How the toggles are expressed (per-component booleans in the lab tfvars, or separate pipeline stages) — OD-31. (OD-31 → [platform ADR-0059: Lab toggles are enable_* variables applied by a lab on/off pipeline](ADR-0059-lab-toggles-are-enable-variables-applied-by-a-lab-on-off-pip.md))
