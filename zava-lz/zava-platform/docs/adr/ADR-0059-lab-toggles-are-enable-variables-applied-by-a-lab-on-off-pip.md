# ADR-0059: Lab toggles are enable_* variables applied by a lab on/off pipeline

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-31 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0006: Expensive components are toggleable; foundations stay deployed](ADR-0006-expensive-components-are-toggleable-foundations-stay-deploye.md) |

## Context and problem statement

How the toggleable components are switched on and off.

## Considered options

- **enable_* variables** (chosen)
- **Separate stacks**
- **Mix**

## Decision outcome

Chosen option: **enable_* variables**.

Each costly component has a boolean `enable_<component>` variable. The lab profile sets them; a manual "lab on/off" pipeline applies an override file that flips them. Each stack keeps one state.

### Consequences

- Good: One code path; the plan shows exactly what is created or destroyed.
- Bad: Turning the firewall off removes the next hop of every spoke route (no egress while off).
