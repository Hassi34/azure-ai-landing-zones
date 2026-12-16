# ADR-0001: Record decisions as ADRs with a design document per repository

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0090: Consolidate into five repositories by owner and release cadence](ADR-0090-consolidate-into-five-repositories-by-owner-and-release-cade.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |

## Context and problem statement

The Zava planning session produced roughly 75 decisions across the platform, AI gateway,
agent landing zone and portal. They must stay readable after the folders in `zava-lz/` are split
into separate Azure Repos repositories, and they must be traceable when the blueprint is reused at the
hospital.

## Considered options

- **ADRs + design doc per repo** (chosen) — one ADR per decision plus `docs/design.md` in every repository
- **Single design document** — one consolidated document in `zava-lz/docs`
- **Both** — consolidated document plus ADRs

## Decision outcome

Chosen option: **ADRs + design doc per repo**.

- Every decision gets a MADR-style ADR. Follow-up answers that refine one decision (for example the
  trace-logging details) are recorded in the same ADR.
- Organisation-wide ADRs (regions, naming, tags, repository model, CI/CD, subscriptions) live in
  `zava-lz/docs/adr`. Repository-specific ADRs live in `<repo>/docs/adr` and link to the shared ones.
- Each repository has `docs/design.md` describing its design at the decided level and listing the
  decisions still open.
- `zava-lz/docs/architecture.md` is the overall architecture and the index of open decisions.

### Consequences

- Good: Decisions travel with the code when folders become repositories.
- Good: Interview-ready trail of why each choice was made.
- Bad: Many small files; the indexes in each `docs/adr/README.md` must be kept current.
