# ADR-0023: Existing Microsoft 365 tenant on Entra ID Free

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0052: Privileged access on Entra ID Free: break-glass, security defaults, minimal standing roles](ADR-0052-privileged-access-on-entra-id-free-break-glass-security-defa.md) |

## Context and problem statement

`contoso.com` is a verified domain in an existing tenant with Microsoft 365. Licensing is Entra ID
Free: no Conditional Access, no PIM, no access reviews.

## Considered options

- **Existing tenant with M365** (chosen)
- **Entra ID Free** (chosen) — PIM/CA documented as hospital requirements
- **New tenant**
- **Entra ID P1/P2**

## Decision outcome

Chosen option: **Existing tenant with M365 + Entra ID Free**.

Zava uses the existing tenant. Capabilities that need Entra ID P1/P2 (Conditional Access, PIM,
access reviews, risk policies) are designed and documented as mandatory for the hospital, with
compensating controls in the lab (see the privileged-access ADR).

### Consequences

- Good: No licence cost; SharePoint available as a knowledge source.
- Bad: Entra sign-in log export to Log Analytics needs P1/P2, limiting sign-in audit evidence in the lab.
- Bad: Entra Agent ID availability under Free licensing is unverified.

## Open follow-ups (not decided here)

- Resolved: Accept limited sign-in audit evidence or license P1 — OD-15. (OD-15 → [platform ADR-0064: Accept no sign-in logs in the audit trail on Entra ID Free](ADR-0064-accept-no-sign-in-logs-in-the-audit-trail-on-entra-id-free.md))
- Resolved: Entra Agent ID licensing — OD-14. (OD-14 → [ai-platform ADR-0032: Use the agent identities Foundry provisions; agent security features documented](../../../zava-ai-platform/docs/adr/ADR-0032-use-the-agent-identities-foundry-provisions-agent-security-f.md))
