# ADR-0162: Purge the soft-deleted Foundry account on destroy

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0153: Foundry account and projects with Agent Service standard setup](ADR-0153-foundry-account-and-projects-with-agent-service-standard-set.md)<br>platform ADR-0122: build the whole lab, tear down within a day, rebuild on demand |

## Context and problem statement

A deleted Foundry (AIServices) account stays soft-deleted for 48 hours; creating one with the same name fails
meanwhile. The lab is torn down and rebuilt on demand with the same names (platform ADR-0122). Reported by the
staff knowledge assistant session.

## Considered options

- **Purge right after destroy** (chosen) — an `azapi_resource_action` (DELETE on the deletedAccounts
  resource, `when = "destroy"`) that the account depends on, so it runs after the account is gone
- **Restore on create** — set `restore = true` when a deleted account exists; needs a lookup and brings back
  old state

## Decision outcome

Chosen option: **Purge right after destroy**, controlled by `purge_soft_deleted_on_destroy` (default true; set
false in production to keep the recovery window). The template also outputs the account's principal ID
(`foundry.account_principal_id`). Key Vault (purge protection) and App Configuration are recovered on rebuild by
the azurerm provider defaults instead.

### Consequences

- Good: a rebuild the next day reuses every name.
- Bad: a destroyed account can't be recovered when the switch is on.
