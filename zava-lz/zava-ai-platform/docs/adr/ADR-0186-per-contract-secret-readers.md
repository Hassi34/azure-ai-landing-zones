# ADR-0186: Readers of a contract's secrets get access to those secrets only

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — gateway (access-contract module, access-contracts stack) |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0105: Access contract rules enforced in code](ADR-0105-access-contract-rules-enforced-in-code.md)<br>ska ADR-0102: the ska pipelines fetch the contract key at run time |

## Context and problem statement

The staff knowledge assistant's pipelines read their contract key from the gateway Key Vault with their plan
identity. The platform stack's `secret_reader_principal_ids` grants Key Vault Secrets User on the whole vault —
every team's keys.

## Considered options

- **Per-contract readers at secret scope** (chosen)
- **Vault-wide reader** (existing input)
- **Vending grants it** — the secrets don't exist when vending runs

## Decision outcome

Chosen option: **Per-contract readers**. A contract file may set `secret_reader_principal_ids = { name = object
ID }`; the module assigns Key Vault Secrets User on that contract's endpoint and key secrets only. Object IDs are
filled in after vending has created the consumer's identity (runbook). ska contracts carry the commented entry.

### Consequences

- Good: least privilege; the contract PR shows who can read its key.
- Bad: one more post-deploy value per consumer.
