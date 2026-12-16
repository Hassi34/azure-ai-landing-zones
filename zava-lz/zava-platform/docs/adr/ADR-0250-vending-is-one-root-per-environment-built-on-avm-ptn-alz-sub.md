# ADR-0250: Vending is one root per environment built on avm-ptn-alz-sub-vending in existing-subscription mode

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — vending |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0054: Adopt manually created pay-as-you-go subscriptions](ADR-0054-adopt-manually-created-pay-as-you-go-subscriptions.md)<br>[platform ADR-0085: Vending creates each landing zone's state, identities and service connections](ADR-0085-vending-creates-each-landing-zone-s-state-identities-and-ser.md)<br>[platform ADR-0087: Billing account is MOSP pay-as-you-go: manual subscription creation stays](ADR-0087-billing-account-is-mosp-pay-as-you-go-manual-subscription-cr.md)<br>[platform ADR-0093: Identity has one environment; platform and vending have canary and prod](ADR-0093-identity-has-one-environment-platform-and-vending-have-canar.md)<br>[platform ADR-0103: Platform grants vending scoped rights on landing-zone management groups](ADR-0103-platform-grants-vending-scoped-rights-on-landing-zone-manage.md)<br>[platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) |

## Context and problem statement

Landing-zone subscriptions are created by hand (ADR-0054, ADR-0087) and must be adopted: display name, mandatory tags, management group, spokes, identities, state and Azure DevOps objects — for six subscriptions, from one pipeline. The billing account turned out to be a Microsoft Customer Agreement (individual), so programmatic creation is possible later.

## Considered options

- **One root, AVM sub-vending, AzAPI only** (chosen) — `vending/` calls an internal `modules/landing-zone` per definition; it wraps `Azure/avm-ptn-alz-sub-vending/azure`
- **One root per landing zone** — a state and pipeline per subscription
- **azurerm code with a provider alias per subscription** — aliases can't be created per definition file

## Decision outcome

Chosen option: **One root, AVM sub-vending, AzAPI only**.

`vending/` is one Terraform root run per environment (`canary` from `develop`, `prod` from `main`,
ADR-0093) with `environments/<env>/vending.tfvars`; its state is in vending's state account (bootstrap),
container `<env>`, key `terraform.tfstate`. For every definition file it calls `modules/landing-zone`, which
uses `Azure/avm-ptn-alz-sub-vending/azure` 0.3.4 with `subscription_alias_enabled = false`,
`subscription_update_existing = true` (rename to `sub-…`, mandatory tags) and
`subscription_management_group_association_enabled = true`. The root has no azurerm provider: every
resource is AzAPI with an explicit parent ID, so one provider configuration reaches every subscription.
Programmatic creation (MCA) later means setting the alias inputs of the same module.

### Consequences

- Good: One PR onboards a landing zone; the module is the one the ALZ accelerator uses; no provider per subscription.
- Bad: One state holds every landing zone of an environment.
- Bad: AzAPI request bodies are not schema-checked by the mocked tests (types and API versions were checked against azapi 2.13).
- Bad: A subscription must already sit in a management group where vending has rights: platform sets `zava-landingzones` as the default group for new subscriptions; older ones need a one-time move by hand.
