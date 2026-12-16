# ADR-0042: No DDoS Network Protection in the lab

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |

## Context and problem statement

DDoS Network Protection costs ~$2.9k/mo, above the lab budget; there are few public IPs.

## Considered options

- **None in lab, documented** (chosen) — policy set to audit; mandatory for the hospital
- **DDoS IP Protection**

## Decision outcome

Chosen option: **None in lab, documented**.

DDoS Network Protection is not deployed in the lab; the ALZ DDoS policy is set to audit. The production profile requires it.

### Consequences

- Good: Saves most of the budget.
- Bad: Public IPs (firewall, Bastion) have only default infrastructure protection.

## Lab and production profiles

Lab: none. Production: DDoS Network Protection on the hub VNet.
