# ADR-0048: Free CSPM plus Defender for AI services

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |

## Context and problem statement

Defender plans cost scales with resources; the owner asked for the least cost.

## Considered options

- **Free CSPM + AI** (chosen) — Foundational CSPM plus Defender for AI services (billed per tokens scanned)
- **Free CSPM only**

## Decision outcome

Chosen option: **Free CSPM + AI**.

Foundational CSPM (free) everywhere, plus Defender for AI services on subscriptions with Foundry/AI resources. Other paid plans are documented for the hospital.

### Consequences

- Good: AI threat detection (prompt injection, jailbreak, data leakage alerts) at near-zero lab cost.
- Bad: No Defender for APIs, Key Vault, Storage, Containers or CSPM in the lab.

## Lab and production profiles

Lab: Foundational CSPM + Defender for AI services. Production: add the paid plans the hospital needs (documented).
