# ADR-0002: Zava is both a reusable blueprint and a lab

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0005: Monthly cost envelope of $300–$1,000](ADR-0005-monthly-cost-envelope-of-300-1-000.md)<br>[platform ADR-0006: Expensive components are toggleable; foundations stay deployed](ADR-0006-expensive-components-are-toggleable-foundations-stay-deploye.md) |

## Context and problem statement

Zava (contoso.com) is the owner's own tenant, used as a stand-in for the hospital where the
owner will work as an AI platform engineer. The work could be optimised for learning, for a reusable
blueprint, or both.

## Considered options

- **Both** (chosen) — production-quality Terraform reusable at the hospital, deployed in Zava with cost-reduced settings
- **Learning lab only** — production-shaped, optimised for learning and low cost
- **Reusable blueprint** — code and docs are the product; deployment is only validation

## Decision outcome

Chosen option: **Both**.

All code is written to production standard. Every layer supports two settings profiles:
**lab** (what runs in Zava within budget) and **production** (what the hospital would run).
Where the two differ, the ADR states both.

### Consequences

- Good: The same code base serves interview preparation and day-one hospital work.
- Bad: Every costly component needs a documented lab/production difference, which adds design and test effort.
