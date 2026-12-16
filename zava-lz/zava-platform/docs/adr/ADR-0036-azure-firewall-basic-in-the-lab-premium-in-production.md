# ADR-0036: Azure Firewall Basic in the lab, Premium in production

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0037: Default-deny egress with per-landing-zone allow-lists](ADR-0037-default-deny-egress-with-per-landing-zone-allow-lists.md)<br>[platform ADR-0038: Landing zones change firewall rules only by PR to this repository](ADR-0038-landing-zones-change-firewall-rules-only-by-pr-to-this-repos.md)<br>[platform ADR-0006: Expensive components are toggleable; foundations stay deployed](ADR-0006-expensive-components-are-toggleable-foundations-stay-deploye.md) |

## Context and problem statement

Approximate costs: Premium ~$1.3k/mo (TLS inspection, IDPS), Standard ~$0.9k (DNS proxy), Basic ~$0.3k.

## Considered options

- **Lab Basic, prod Premium** (chosen) — fits budget; Premium documented for the hospital
- **Lab Standard, prod Premium**
- **Premium everywhere**
- **Third-party NVA**

## Decision outcome

Chosen option: **Lab Basic, prod Premium**.

The hub firewall is Azure Firewall Basic in the lab profile and Premium in the production profile, both with a firewall policy.

### Consequences

- Good: Lowest-cost real firewall with application (FQDN) rules.
- Bad: Basic has no DNS proxy (no FQDNs in network rules), threat intelligence in alert mode only, ~250 Mbps, and needs a management subnet.
- Bad: TLS inspection and IDPS are not exercised in the lab.

## Lab and production profiles

Lab: Basic, toggleable. Production: Premium with TLS inspection and IDPS.

## Open follow-ups (not decided here)

- Resolved: Confirm Basic's limits are acceptable for the lab — OD-21. (OD-21 → [platform ADR-0074: Accept Azure Firewall Basic limits in the lab](ADR-0074-accept-azure-firewall-basic-limits-in-the-lab.md))
