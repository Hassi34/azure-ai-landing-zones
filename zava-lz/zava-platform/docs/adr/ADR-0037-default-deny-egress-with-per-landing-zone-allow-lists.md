# ADR-0037: Default-deny egress with per-landing-zone allow-lists

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0038: Landing zones change firewall rules only by PR to this repository](ADR-0038-landing-zones-change-firewall-rules-only-by-pr-to-this-repos.md)<br>[platform ADR-0036: Azure Firewall Basic in the lab, Premium in production](ADR-0036-azure-firewall-basic-in-the-lab-premium-in-production.md) |

## Context and problem statement

Spokes can get general internet access or be default-deny.

## Considered options

- **Default deny + allow-lists** (chosen) — all spokes route 0.0.0.0/0 to the firewall; only declared FQDNs/service tags allowed
- **Deny only in PHI**

## Decision outcome

Chosen option: **Default deny + allow-lists**.

Every spoke's route table sends 0.0.0.0/0 to the hub firewall. Only explicitly declared destinations are allowed, per landing zone.

### Consequences

- Good: Data-exfiltration paths are explicit and reviewable.
- Bad: Every new dependency (APIM management plane, Foundry agents, build agents) needs a rule first.
