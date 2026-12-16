# ADR-0043: Spoke-to-spoke traffic goes through the hub firewall

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0037: Default-deny egress with per-landing-zone allow-lists](ADR-0037-default-deny-egress-with-per-landing-zone-allow-lists.md) |

## Context and problem statement

Agents in application spokes call the AI gateway in its own spoke.

## Considered options

- **Via hub firewall** (chosen) — UDRs; inspected and logged
- **Private endpoint per app spoke**

## Decision outcome

Chosen option: **Via hub firewall**.

Traffic between spokes (e.g. agent landing zone → AI gateway) is routed through the hub firewall and allowed by explicit network/application rules.

### Consequences

- Good: One inspection and logging point.
- Bad: Firewall throughput (Basic ~250 Mbps) and rule upkeep.
