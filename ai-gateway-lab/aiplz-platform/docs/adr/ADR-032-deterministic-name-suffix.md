# ADR-032: Deterministic suffix from the subscription ID instead of a random suffix

- Status: Accepted (2026-11-29)
- Repository: aiplz-platform (`modules/naming`)
- Refines: ADR-020 (naming convention)

## Context

Globally unique names (APIM `apim-aiplz-<env>-eus2-<sfx>`, Foundry `aif-aiplz-<env>-eus2-<sfx>`, state account
`staiplztf<sfx>`, registry `cragentsta<sfx>`) need a suffix. The original design planned a random suffix chosen at
bootstrap. A random value has to be stored and handed to every stack of three repositories (variable groups,
tfvars), and a stack run without it computes different names. Stacks must find each other's resources by name and
may not read each other's state (brief §2, AI Citadel's `check-no-remote-state`).

## Decision

`modules/naming` derives the suffix: `substr(sha256("<subscription id>/aiplz"), 0, 5)`, five lowercase hex
characters, the way AI Citadel's naming module derives its seed. Every stack in every repository computes the same
names from the subscription ID alone. `name_suffix` (variable groups: `NAME_SUFFIX`) overrides it only to move off a
name still held by a soft-deleted resource; bootstrap prints the derived value.

## Consequences

- Good: no stored secret-like value, no ordering dependency; a fresh clone, a pipeline and a laptop compute the same
  names; the naming module's tests pin them.
- Good: names stay stable across a full teardown and rebuild in the same subscription.
- Bad: the suffix is guessable from the subscription ID. Names are not secrets (every control is identity- and
  network-based), so this costs nothing real.
- Bad: rebuilding while a soft-deleted APIM or Foundry still holds a name needs a purge or the override.

## Alternatives considered

- `random_string` at bootstrap, passed through variable groups: one more value to keep in sync; a local run without
  it silently plans new names.
- No suffix: collides with every other tenant using the same convention.

## Production alternative

The same derivation (or names allocated by the subscription vending process and published as variables), with an
explicit override for soft-delete collisions.

## Related

ADR-020 · `modules/naming/README.md` · citadel.md §1.4.
