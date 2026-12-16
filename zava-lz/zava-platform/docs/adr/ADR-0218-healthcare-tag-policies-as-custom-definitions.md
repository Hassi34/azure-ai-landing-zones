# ADR-0218: Healthcare tag policies as custom definitions

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0021: Healthcare tag set, enforced by policy](ADR-0021-healthcare-tag-set-enforced-by-policy.md) |

## Context and problem statement

platform ADR-0021 denies subscriptions and resource groups without the tag set and inherits tags onto resources. Azure services and DeployIfNotExists policies create resource groups without tags.

## Considered options

- **Custom definitions with name exclusions**
- **Built-in tag policies**

## Decision outcome

Chosen option: **Custom definitions with name exclusions**.

Initiative `AIC-Enforce-Healthcare-Tags` (assignment `Enforce-HC-Tags` at the intermediate root): for each of the eight tags, deny subscriptions and resource groups without it (skipping NetworkWatcherRG, DefaultResourceGroup-*, ME_*, MC_*, AzureBackupRG*, and the service health and Defender export groups) and Modify-inherit it from the resource group.

### Consequences

- Good: Service-created resource groups don't fail; one place for the tag set.
- Bad: Exclusion patterns must grow when a new service creates its own resource groups.
