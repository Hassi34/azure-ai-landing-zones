# ADR-0015: Use the default azure-api.net hostname

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0004: APIM Developer (internal) in dev, StandardV2 with private endpoint in prod](ADR-0004-apim-developer-internal-in-dev-standardv2-with-private-endpo.md)<br>[platform ADR-0039: Central private DNS with Private DNS Resolver and policy-created records](../../../zava-platform/docs/adr/ADR-0039-central-private-dns-with-private-dns-resolver-and-policy-cre.md) |

## Context and problem statement

Custom domains need certificates and DNS; default hostnames need none.

## Considered options

- **Default azure-api.net** (chosen)
- **Custom private domain**
- **Internal PKI**

## Decision outcome

Chosen option: **Default azure-api.net**.

The gateway uses APIM's default `*.azure-api.net` hostnames. Private resolution: per-FQDN zones for the Developer `internal` instance, `privatelink.azure-api.net` for the StandardV2 private endpoint.

### Consequences

- Good: No certificate lifecycle in the lab.
- Bad: Clients bind to Azure-generated names; changing later means re-pointing clients.
