# ADR-0025: Microsoft Purview is out of scope

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |

## Context and problem statement

Purview offers sensitivity labels, DSPM for AI and audit of AI interactions; several features need E5-level licensing.

## Considered options

- **Out of scope** (chosen)
- **Free/included features only**
- **Trial and build it**

## Decision outcome

Chosen option: **Out of scope**.

Purview is not part of Zava. Data governance for AI is documented as a hospital topic.

### Consequences

- Good: Less scope and no licence dependency.
- Bad: No sensitivity-label-aware retrieval or DSPM for AI in the lab.
