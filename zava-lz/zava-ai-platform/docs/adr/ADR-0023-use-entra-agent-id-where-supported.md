# ADR-0023: Use Entra Agent ID where supported

| | |
|---|---|
| Status | Accepted — amended by [ai-platform ADR-0032: Use the agent identities Foundry provisions; agent security features documented](ADR-0032-use-the-agent-identities-foundry-provisions-agent-security-f.md) |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0023: Existing Microsoft 365 tenant on Entra ID Free](../../../zava-platform/docs/adr/ADR-0023-existing-microsoft-365-tenant-on-entra-id-free.md) |

## Context and problem statement

Microsoft Entra Agent ID gives agents dedicated identities governed like users/apps.

## Considered options

- **Yes, where supported** (chosen) — fall back to managed identities otherwise
- **Managed identities only**

## Decision outcome

Chosen option: **Yes, where supported**.

Agents use Entra Agent IDs where Foundry supports them; otherwise project or Hosted Agent managed identities.

### Consequences

- Good: Agent identities are first-class and auditable.
- Bad: Feature coverage and licensing with Entra ID Free are uncertain.

## Open follow-ups (not decided here)

- Resolved: Availability/licensing under Entra ID Free — OD-14. (OD-14 → [ai-platform ADR-0032: Use the agent identities Foundry provisions; agent security features documented](ADR-0032-use-the-agent-identities-foundry-provisions-agent-security-f.md))
