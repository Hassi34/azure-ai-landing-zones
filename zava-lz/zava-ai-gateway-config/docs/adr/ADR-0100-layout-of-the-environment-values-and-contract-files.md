# ADR-0100: Layout of the environment values and contract files

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-gateway-config — environment values |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [gateway-config ADR-0001: Teams onboard to the gateway by pull request](ADR-0001-teams-onboard-to-the-gateway-by-pull-request.md)<br>[ai-platform ADR-0107: Fork scope beyond ADR-0030: what was removed and how environments are run](../../../zava-ai-platform/docs/adr/ADR-0107-fork-scope-beyond-adr-0030-what-was-removed-and-how-environm.md)<br>[platform ADR-0117: Pipeline settings in variable groups; environment values committed per layer](../../../zava-platform/docs/adr/ADR-0117-pipeline-settings-in-variable-groups-environment-values-comm.md) |

## Context and problem statement

The gateway stacks read their values from this repository; pipelines check it out next to zava-ai-platform.

## Considered options

- **One folder per environment, one file per stack and per contract** (chosen)
- **One file per environment**

## Decision outcome

Chosen option: **One folder per environment, one file per stack and per contract**.

- `<env>/common.tfvars` (every stack), `<env>/<stack>.tfvars` for `network`, `platform`,
  `gateway-config`, `llm-backend-onboarding` (`app-hosting` only in the production profile),
  `<env>/access-contracts/<use-case>.tfvars` (one state each).
- No subscription IDs or other identifiers: `subscription_id` comes from `TF_VAR_subscription_id`
  (variable group `vg-aigw-<env>`), everything else is found by name.
- `*.tfvars.example` files are never applied: `TEMPLATE.tfvars.example` for new contracts, and contracts
  waiting for an API (the portal backend).

### Consequences

- Good: A contract PR touches one small file; the gateway CI plans every file against the stacks.
- Bad: Changes that need both repositories (a new variable) need two PRs in order.
