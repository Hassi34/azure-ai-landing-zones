# ADR-0074: Accept Azure Firewall Basic limits in the lab

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-21 (open decisions in docs/architecture.md) |

## Context and problem statement

Basic: no DNS proxy, threat intelligence alert-only, ~250 Mbps.

## Considered options

- **Accept** (chosen)
- **Standard when needed**

## Decision outcome

Chosen option: **Accept**.

The lab uses Basic only; FQDN filtering uses application rules. Premium remains the production SKU.

### Consequences

- Good: Predictable lab cost.
- Bad: FQDN network rules and DNS-proxy behaviour are never tested in the lab.
