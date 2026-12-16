# ADR-0209: One names module for all platform roots

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0080: Layers find each other by deterministic names and data lookups](ADR-0080-layers-find-each-other-by-deterministic-names-and-data-looku.md)<br>[platform ADR-0020: CAF naming with a short suffix only where uniqueness requires](ADR-0020-caf-naming-with-a-short-suffix-only-where-uniqueness-require.md)<br>[platform ADR-0058: Short codes for regions, workloads and subscriptions](ADR-0058-short-codes-for-regions-workloads-and-subscriptions.md)<br>[platform ADR-0081: No environment suffix for single-purpose subscriptions](ADR-0081-no-environment-suffix-for-single-purpose-subscriptions.md) |

## Context and problem statement

Policy parameters in governance point at resources that management and connectivity create (workspace, DCRs, DNS zones). Other layers look them up by name.

## Considered options

- **`platform/names`** — one module returns every platform name and resource ID
- **Repeat names in each root**

## Decision outcome

Chosen option: **`platform/names`**.

`platform/names` wraps `modules/naming` and adds CAF abbreviations the shared module lacks (afw, afwp, bas,
pip, dnspr, vnm, ampls, dcr, ag). Key names: `rg-mgmt-eus2-001`, `log-mgmt-eus2-001`, `rg-hub-eus2-001`,
`rg-hub-dns-eus2-001`, `vnet-hub-eus2-001`, `afw-hub-eus2-001`, `afwp-hub-eus2-001`, `dnspr-hub-eus2-001`,
`bas-hub-eus2-001`, `vnm-hub-eus2-001`, `ipam-{platform,nonprod,prod}-eus2`, `ampls-hub-eus2-001`,
`ag-mgmt-eus2-001`.

### Consequences

- Good: A name changes in one place; tests compare policy parameters with created resources.
- Bad: The extra abbreviations should move into `modules/naming`.
