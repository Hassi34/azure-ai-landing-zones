# ADR-0251: Landing zones are defined in one YAML file each

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — vending |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0054: Adopt manually created pay-as-you-go subscriptions](ADR-0054-adopt-manually-created-pay-as-you-go-subscriptions.md)<br>[platform ADR-0085: Vending creates each landing zone's state, identities and service connections](ADR-0085-vending-creates-each-landing-zone-s-state-identities-and-ser.md) |

## Context and problem statement

Vending needs one reviewable definition per landing zone. Terraform `-var-file` files overwrite a map variable instead of merging it, so one tfvars file per landing zone doesn't work with a single map.

## Considered options

- **One YAML file per landing zone** (chosen) — `fileset` + `yamldecode`, the pattern of the Microsoft landing-zone vending docs
- **One tfvars map per environment** — every change touches one big file
- **One tfvars variable per landing zone** — code changes for every new landing zone

## Decision outcome

Chosen option: **One YAML file per landing zone**.

Definitions live in `vending/environments/<env>/landing-zones/<name>.yaml` (schema in the vending
README). The typed variable of `modules/landing-zone` validates each file; the root checks what spans
files: file name = `name`, no unknown keys, unique subscription IDs, unique workload/environment pairs,
and that canary definitions target `-canary` management groups and prod ones don't. Subscription IDs
appear only in these files. Until the owner confirms which subscription plays which role, the files
carry placeholders (`00000000-0000-0000-0000-…`) and the plan stops on them.

### Consequences

- Good: A landing zone is one small file; the code stays ID-agnostic.
- Bad: YAML has no editor type checking; mistakes show up at plan time (with clear messages).
