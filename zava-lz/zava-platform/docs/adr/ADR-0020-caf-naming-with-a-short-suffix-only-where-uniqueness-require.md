# ADR-0020: CAF naming with a short suffix only where uniqueness requires

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0058: Short codes for regions, workloads and subscriptions](ADR-0058-short-codes-for-regions-workloads-and-subscriptions.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0021: Healthcare tag set, enforced by policy](ADR-0021-healthcare-tag-set-enforced-by-policy.md) |

## Context and problem statement

All repositories need one naming convention, implemented once.

## Considered options

- **CAF + short suffix** (chosen) — `<type>-<workload>-<env>-<region>-<nnn>`; hash suffix only for globally unique names
- **Gateway style** — `<type>-<workload>-<env>-<seed>` everywhere
- **Azure/naming module** — community naming module

## Decision outcome

Chosen option: **CAF + short suffix**.

Names follow `<type>-<workload>-<env>-<region>-<nnn>` with CAF resource abbreviations, e.g.
`apim-aigw-prod-eus2-001`. A short deterministic suffix is added only where a name must be globally
unique (storage accounts, Key Vault, ACR, APIM, Cosmos DB and similar). One shared naming module in
`terraform-modules` implements it for every repository; the forked gateway is adapted to it.

### Consequences

- Good: Readable, consistent names across all layers.
- Bad: The forked gateway's naming module must be replaced or wrapped.

## Open follow-ups (not decided here)

- Resolved: Region abbreviations (e.g. `eus2`, Central US code) and workload short names — OD-22. (OD-22 → [platform ADR-0058: Short codes for regions, workloads and subscriptions](ADR-0058-short-codes-for-regions-workloads-and-subscriptions.md))
