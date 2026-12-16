# ADR-0071: AMPLS ingestion Open first, then PrivateOnly; query Open

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-17 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0046: Hub Azure Monitor Private Link Scope with private ingestion](ADR-0046-hub-azure-monitor-private-link-scope-with-private-ingestion.md) |

## Context and problem statement

PrivateOnly ingestion blocks Azure Monitor resources outside the scope for all networks sharing the DNS.

## Considered options

- **Open first, then PrivateOnly** (chosen)
- **PrivateOnly ingestion now**
- **Open permanently**

## Decision outcome

Chosen option: **Open first, then PrivateOnly**.

The hub AMPLS starts with ingestion and query access modes Open. Ingestion switches to PrivateOnly once every workspace and Application Insights resource has joined; query stays Open (gateway usage export). The Azure Monitor zones are in the ALZ DNS policy set.

### Consequences

- Good: No telemetry breaks while resources are onboarded.
- Bad: The switch is a manual milestone that must be tracked.
