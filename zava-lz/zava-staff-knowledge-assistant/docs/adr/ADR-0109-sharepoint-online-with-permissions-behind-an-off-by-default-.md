# ADR-0109: SharePoint Online with permissions behind an off-by-default switch

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — knowledge |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ska ADR-0003: SharePoint content indexed into AI Search with permissions](ADR-0003-sharepoint-content-indexed-into-ai-search-with-permissions.md)<br>[ska ADR-0002: Synthetic Blob documents and SharePoint Online as knowledge](ADR-0002-synthetic-blob-documents-and-sharepoint-online-as-knowledge.md)<br>[ai-platform ADR-0022: OBO for PHI](../../../zava-ai-platform/docs/adr/ADR-0022-user-delegation-obo-for-phi-managed-identity-for-non-sensiti.md) |

## Context and problem statement

ska ADR-0003 indexes SharePoint content with its permissions. In AI Search this is the SharePoint indexer with ACL ingestion (preview, `2026-08-01-preview`), which needs an Entra app with application permissions and admin consent from the platform. Query-time trimming needs the end user's token in `x-ms-query-source-authorization`; the Foundry Azure AI Search tool queries with the agent's identity, and without a user token ACL-protected documents are never returned.

## Considered options

- **Separate ACL index, federated credential (no secret), Graph `Files.Read.All` + `Sites.Selected`, switch off by default** (chosen)
- Client secret on the app registration
- `Sites.Read.All` / `Sites.FullControl.All` tenant-wide
- Remote SharePoint knowledge source (Microsoft 365 Copilot licences)

## Decision outcome

Chosen option: **Separate ACL index, federated credential (no secret), Graph `Files.Read.All` + `Sites.Selected`, switch off by default**.

- `knowledge/search/sharepoint/*.json`: index `ska-sharepoint` with `permissionFilterOption: enabled`, `UserIds`/`GroupIds` permission fields filled through index projections; one `sharepoint` data source per site with `indexerPermissionOptions` and `FederatedCredentialApplicationId` (the Search identity signs in through the app's federated credential); indexers every two hours.
- `sharepoint.enabled` (false) and the app/tenant/site values live in `knowledge/settings.json`; rendering refuses placeholders. When enabled, the agent gets a second Search tool.
- Safe failure: through the agent, restricted documents are trimmed for everyone until user-token pass-through exists (portal OBO → retrieval). Permission cases in the evaluation are skipped on the agent path and can be checked at the retrieval layer with persona tokens (`--permission-check`).
- Platform asks are in the hand-over (app registration, consent, per-site grants, test groups and users).

### Consequences

- Good: No secret; least-privilege Graph access per site; nothing leaks while the user path is missing.
- Good: Enabling is a settings change once the platform pieces exist.
- Bad: Preview feature; SharePoint indexer has no private endpoint; Conditional Access tenants unsupported.
- Bad: Restricted SharePoint content is not usable by the agent until user identity reaches retrieval.
