# ADR-0052: Privileged access on Entra ID Free: break-glass, security defaults, minimal standing roles

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0023: Existing Microsoft 365 tenant on Entra ID Free](ADR-0023-existing-microsoft-365-tenant-on-entra-id-free.md)<br>[platform ADR-0053: Full RBAC persona model with ALZ custom roles](ADR-0053-full-rbac-persona-model-with-alz-custom-roles.md) |

## Context and problem statement

Without P2 there is no PIM and no Conditional Access.

## Considered options

- **Document + compensate** (chosen) — two break-glass accounts, Security Defaults (MFA), minimal standing roles; PIM/CA documented
- **Get P2 trial**
- **Skip**

## Decision outcome

Chosen option: **Document + compensate**.

- Two cloud-only break-glass accounts with phishing-resistant credentials and sign-in monitoring.
- Security Defaults on (MFA for all users).
- Standing Azure roles granted to groups only and kept minimal; no individual Owner assignments.
- PIM, Conditional Access and access reviews are written into the design as mandatory hospital controls.

### Consequences

- Good: Reasonable baseline with zero licence cost.
- Bad: Standing access instead of just-in-time; Security Defaults can't exclude break-glass accounts.
