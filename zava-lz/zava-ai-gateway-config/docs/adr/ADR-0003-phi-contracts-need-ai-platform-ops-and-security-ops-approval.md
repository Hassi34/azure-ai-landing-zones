# ADR-0003: PHI contracts need AI-Platform-Ops and Security-Ops approval

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-gateway-config — access contracts |
| Decided by | Zava owner (planning session) |
| Resolves | OD-45 (open decisions in docs/architecture.md) |

## Context and problem statement

Access contracts for workloads with DataClassification = PHI carry more risk.

## Considered options

- **AI-Platform-Ops + Security-Ops** (chosen)
- **Add a Privacy-Officers group**
- **AI-Platform-Ops only**

## Decision outcome

Chosen option: **AI-Platform-Ops + Security-Ops**.

A contract PR for a PHI-classified workload needs approvals from both AI-Platform-Ops and Security-Ops (branch policy on `ai-gateway-config`).

### Consequences

- Good: Security sees every PHI access grant.
- Bad: Two approvers to coordinate.
