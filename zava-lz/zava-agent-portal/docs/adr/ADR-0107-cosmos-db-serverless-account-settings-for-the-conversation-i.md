# ADR-0107: Cosmos DB serverless account settings for the conversation index

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — data |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0009: Cosmos DB serverless for the portal's conversation index](ADR-0009-cosmos-db-serverless-for-the-portal-s-conversation-index.md)<br>[portal ADR-0106: Conversation index holds metadata only; transcripts stay with the agent](ADR-0106-conversation-index-holds-metadata-only-transcripts-stay-with.md)<br>[platform ADR-0088: Shared modules: naming, tags, private-endpoint, subnet-baseline, budget](../../../zava-platform/docs/adr/ADR-0088-shared-modules-naming-tags-private-endpoint-subnet-baseline.md) |

## Context and problem statement

portal ADR-0009 chose Cosmos DB for NoSQL, serverless, local auth off, private endpoint. Settings left:
partitioning, indexing, backup, data-plane rights, DNS.

## Considered options

- **One container partitioned by `/userId`, narrow index, periodic local backup, built-in data role** (chosen)
- **Container per user / hierarchical keys**
- **Continuous backup**

## Decision outcome

Chosen option: **One container partitioned by `/userId`, narrow index, periodic local backup, built-in data role**.

- Account `cosmos-portal-<env>-eus2-<sfx>`: serverless, Session consistency, single region, no zone
  redundancy, `local_authentication_enabled = false`, public network off, `access_key_metadata_writes_enabled =
  false`, no Azure-services bypass, TLS 1.2. Microsoft-managed encryption keys.
- Database `portal`, container `conversations`, partition key `/userId` (v2); indexing only `/userId` and
  `/updatedAt` (the one query: a user's conversations by last activity).
- Backup: periodic, every 4 hours, 8 hours kept, local redundancy — the two included copies.
- The backend gets *Cosmos DB Built-in Data Contributor* scoped to the `portal` database.
- Private endpoint `pep-portal-<env>-eus2-001-cosmos` (group `Sql`) through `modules/private-endpoint` without a
  DNS zone group: Azure Policy adds it.

### Consequences

- Good: Single-partition reads and queries per user; near-zero cost at lab volume.
- Good: Entra-only, private.
- Bad: Local backup redundancy: a regional loss loses the index (users start new conversations).
- Bad: checkov's CKV_AZURE_140 doesn't know `local_authentication_enabled` (false positive, baselined); CMK (CKV_AZURE_100) not used.
