# ADR-0111: Break-glass accounts and Security Defaults by documented runbook

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |

## Context and problem statement

Creating Global Administrator accounts and switching Security Defaults needs the highest Entra privileges; the identity pipeline deliberately has none of them.

## Considered options

- **Manual runbook** (chosen)
- **Separate local Terraform root with admin credentials**

## Decision outcome

Chosen option: **Manual runbook**.

`identity/RUNBOOK-break-glass.md` describes creating two cloud-only emergency access accounts (Global Administrator, phishing-resistant credentials such as FIDO2 keys; Security Defaults applies to them too, since it allows no exclusions), enabling Security Defaults and alerting on their sign-ins. No passwords ever pass through Terraform state.

### Consequences

- Good: Highest-privilege objects never depend on a pipeline.
- Bad: Manual steps, checked by review rather than code.
