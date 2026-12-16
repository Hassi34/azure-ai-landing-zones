# ADR-0033: Microsoft-managed encryption keys

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |

## Context and problem statement

Customer-managed keys (CMK) add Key Vault/HSM cost, key lifecycle and outage risk.

## Considered options

- **Platform keys only** (chosen) — Microsoft-managed keys; CMK documented as hospital requirement
- **CMK in corp-phi only**
- **CMK everywhere**

## Decision outcome

Chosen option: **Platform keys only**.

All services use Microsoft-managed keys in Zava. The CMK initiative is not enforced.

### Consequences

- Good: No key management overhead or extra cost.
- Bad: CMK patterns (Storage, Cosmos, Search, Foundry) are not exercised.

## Lab and production profiles

Lab: platform-managed keys. Production (hospital): CMK expected for PHI stores — documented, not built.
