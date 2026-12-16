# ADR-0001: Staff knowledge assistant as the first workload, in Corp-PHI

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-staff-knowledge-assistant — staff knowledge assistant |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0017: Own generic agent landing zone template](../../../zava-ai-platform/docs/adr/ADR-0017-own-generic-agent-landing-zone-template.md)<br>[platform ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups](../../../zava-platform/docs/adr/ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md) |

## Context and problem statement

The first workload should prove portal → gateway → agent → knowledge end to end.

## Considered options

- **Staff knowledge assistant** (chosen) — answers staff questions from synthetic policies, SOPs and formulary
- **corp-phi placement** (chosen) — exercise PHI controls from day one
- **Clinical note summarizer**
- **IT/ops service-desk agent**

## Decision outcome

Chosen option: **Staff knowledge assistant + corp-phi placement**.

The staff knowledge assistant is built from the agent landing zone template, in dev and prod subscriptions under `zava-corp-phi`, and is used through the agent portal.

### Consequences

- Good: Exercises retrieval, user-level trimming, PHI anonymisation and the portal path.
- Bad: Corp-PHI rules (no web grounding) apply from the start.
