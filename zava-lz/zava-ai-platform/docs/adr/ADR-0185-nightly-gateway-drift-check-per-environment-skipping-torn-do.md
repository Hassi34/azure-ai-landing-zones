# ADR-0185: Nightly gateway drift check per environment, skipping torn-down states

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0119: Nightly drift pipeline raises an Azure Boards issue](../../../zava-platform/docs/adr/ADR-0119-nightly-drift-pipeline-raises-an-azure-boards-issue.md)<br>[platform ADR-0122: Build the whole lab, then tear down the cost layers within a day](../../../zava-platform/docs/adr/ADR-0122-build-the-whole-lab-then-tear-down-the-cost-layers-within-a-day.md)<br>[ai-platform ADR-0180: Gateway pipeline deploys one environment per run](ADR-0180-gateway-pipeline-deploys-one-environment-per-run-chosen-by-g.md)<br>[ai-platform ADR-0181: Access contracts are discovered at run time](ADR-0181-access-contracts-are-discovered-at-run-time-and-planned-in-o.md)<br>[ai-platform ADR-0182: Gateway pipelines check out three repositories side by side](ADR-0182-gateway-pipelines-check-out-three-repositories-side-by-side.md) |

## Context and problem statement

The platform's nightly drift pipeline (`zava-platform/pipelines/drift.yml`) checks out one repository
and plans a fixed list of roots. The gateway needs three repositories side by side, has four stacks plus
a run-time list of access contracts per environment, and is torn down most days (platform ADR-0122): a
plan of a destroyed environment shows everything "to create", which isn't drift.

## Considered options

- **Own drift pipeline: one job per environment, one script plans every state** (chosen)
- **Add the gateway to the platform's drift pipeline** — single-repository, fixed list
- **One job per stack** — ten jobs a night repeating checkouts and installs

## Decision outcome

Chosen option: **Own drift pipeline**: `pipelines/drift.yml`, scheduled 05:30 UTC on `main` (`always: true`),
after the platform layers' run.

- One job per environment, linked to `vg-aigw-<env>`, signed in as the **plan** identity only. dev is
  checked with the `develop` branches of this repository and the config repository, prod with their `main`
  (the code and values each environment was last applied from).
- `pipelines/scripts/drift.sh` plans network → platform → gateway-config → llm-backend-onboarding (those with
  a var file) and every access contract (`common.sh` finds them as the gateway pipeline does), each with
  its own state key and `-lock=false -detailed-exitcode`.
- A state with no resources (`terraform state list` is empty: torn down or never deployed) is skipped.
- On drift: `plan_summary.py` writes the summary (also added to the run page) and `drift_issue.py` creates or
  comments on the open Azure Boards issue `Drift: aigw-<env>/<stack>` or
  `Drift: aigw-<env>/access-contracts/<use-case>`, the platform's title pattern. Both scripts come from
  `zava-platform`.
- A failed plan or issue update is reported after every other state has been checked, and fails the run.

### Consequences

- Good: Drift in a running gateway is visible the next morning; a torn-down lab raises nothing.
- Good: Two jobs a night, plan rights only.
- Bad: An environment torn down only partly is checked stack by stack; a stack whose dependencies are gone
  fails its plan and the run.
- Bad: The pipeline's build identity needs permission to create and comment on work items (as for the
  platform's drift pipeline).
