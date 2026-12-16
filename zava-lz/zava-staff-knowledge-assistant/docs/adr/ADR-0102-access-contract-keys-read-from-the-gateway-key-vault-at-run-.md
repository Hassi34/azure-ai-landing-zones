# ADR-0102: Access contract keys read from the gateway Key Vault at run time

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0154: Landing zone owns the gateway connection](../../../zava-ai-platform/docs/adr/ADR-0154-landing-zone-owns-the-foundry-connection-to-the-ai-gateway-k.md)<br>[ai-platform ADR-0011: Subscription key plus Entra JWT with app roles](../../../zava-ai-platform/docs/adr/ADR-0011-subscription-key-plus-entra-jwt-with-app-roles-for-every-con.md)<br>[platform ADR-0123: Cross-landing-zone access granted by vending](../../../zava-platform/docs/adr/ADR-0123-cross-landing-zone-access-granted-by-vending.md) |

## Context and problem statement

Terraform needs the `ska-assistant` key (`TF_VAR_ai_gateway_subscription_key`, ephemeral, in plan **and** apply) and the knowledge job needs the `ska-search-embeddings` key. The gateway writes both to its Key Vault, which has no public access; keys change whenever the lab is rebuilt.

## Considered options

- **`AzureKeyVault@2` with the plan service connection reads only the needed secret at run time** (chosen)
- Secret variable typed into `vg-ska-<env>` by hand
- Key Vault-linked variable group
- The gateway pipeline writes the keys into this landing zone's variable group

## Decision outcome

Chosen option: **`AzureKeyVault@2` with the plan service connection reads only the needed secret at run time**.

- Jobs run on the Managed DevOps Pool (private network) and call `AzureKeyVault@2` with `sc-ska-<env>-plan` (a compile-time name) and `SecretsFilter` set to one secret. The secret is mapped into `env` explicitly, never echoed.
- The vault name `kv-aigw-<env>-eus2-<sfx>` is a non-secret value in `pipelines/variables/<env>.yml` (placeholder until the gateway exists).
- A destroy run needs no key (it writes no connection), so it passes a dummy value and still works after the gateway is gone.
- The plan identities need Key Vault Secrets User on the two secrets only (hand-over).

### Consequences

- Good: No manual copying after a rebuild; the key never sits in a variable group or in state.
- Good: The service connection is named at compile time, which Azure DevOps requires for tasks.
- Bad: A cross-subscription role on the gateway's secrets is needed (vending or gateway change).
- Bad: If the task needs ARM read on the vault as well, the plan identities also need Reader on it (to verify).
