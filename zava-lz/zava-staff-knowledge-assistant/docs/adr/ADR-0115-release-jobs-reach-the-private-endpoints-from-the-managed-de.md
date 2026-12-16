# ADR-0115: Release jobs reach the private endpoints from the Managed DevOps Pool through the hub firewall

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — network |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0123: Cross-landing-zone access granted by vending](../../../zava-platform/docs/adr/ADR-0123-cross-landing-zone-access-granted-by-vending.md)<br>[ska ADR-0002: Synthetic Blob documents and SharePoint Online as knowledge](ADR-0002-synthetic-blob-documents-and-sharepoint-online-as-knowledge.md) |

## Context and problem statement

Search, document storage and Foundry have public network access off. The release jobs call their data planes.

## Considered options

- **Run on `mdp-devops-eus2-001` (DevOps spoke) and route through the hub firewall to the ska private endpoints** (chosen)
- Temporarily enable public access during releases
- Self-hosted agent inside the ska spoke

## Decision outcome

Chosen option: **Run on `mdp-devops-eus2-001` (DevOps spoke) and route through the hub firewall to the ska private endpoints**.

- Needs a network rule from the DevOps agents subnet to the ska private-endpoint subnets on 443 and DNS through the hub resolver (hand-over). AI Search's own outbound calls (indexers, SharePoint, gateway vectorizer) do not use the spoke or the firewall.
- The existing `rcg-ska` rule for Entra and Graph from the spokes is not needed by the indexer (it runs in Search's environment); it stays for code that calls Graph later.

### Consequences

- Good: No public endpoints; one pool for all repositories.
- Bad: Depends on platform firewall rules; a missing rule shows as timeouts in the release.
