# ADR-0049: Azure Monitor Baseline Alerts without Sentinel

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0019: Nine subscriptions, created manually under pay-as-you-go billing](ADR-0019-nine-subscriptions-created-manually-under-pay-as-you-go-bill.md) |

## Context and problem statement

Security operations could use Sentinel, AMBA or both.

## Considered options

- **AMBA only** (chosen) — baseline alerts and service health to email/Teams; Sentinel documented
- **Sentinel + AMBA**
- **Sentinel only**
- **Neither**

## Decision outcome

Chosen option: **AMBA only**.

Azure Monitor Baseline Alerts are deployed for the platform plus service health alerts. Sentinel is not deployed.

### Consequences

- Good: Low cost, standard alert coverage.
- Bad: No SIEM correlation or incident management in the lab; the Security subscription has little content.
