# ADR-0181: Access contracts are discovered at run time and planned in one stage pair

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0180: Gateway pipeline deploys one environment per run](ADR-0180-gateway-pipeline-deploys-one-environment-per-run-chosen-by-g.md)<br>[ai-platform ADR-0105: Access contract rules enforced in code](ADR-0105-access-contract-rules-enforced-in-code.md)<br>[ai-platform ADR-0107: Fork scope beyond ADR-0030](ADR-0107-fork-scope-beyond-adr-0030-what-was-removed-and-how-environm.md)<br>gateway-config ADR-0001: teams onboard to the gateway by pull request<br>gateway-config ADR-0100: layout of the environment values and contract files |

## Context and problem statement

Each access contract is its own Terraform state, `access-contracts/<use-case>.tfstate`, with var file
`zava-ai-gateway-config/<env>/access-contracts/<use-case>.tfvars` (today `ska-assistant` and
`ska-search-embeddings`). App teams onboard by a pull request to the config repository only
(gateway-config ADR-0001); the Taskfile and `scripts/ci/check-config.sh` find the contracts by listing
that folder. Azure Pipelines can't list files of another repository at compile time.

## Considered options

- **Runtime loop: one stage pair plans and applies every contract file found** (chosen)
- **Compile-time parameter listing the contracts, one stage pair per contract**
- **Compile-time list read from a template file in the config repository**

## Decision outcome

Chosen option: **Runtime loop**.

- `pipelines/templates/access-contracts.yml` adds `plan_/apply_aigw_<env>_access_contracts`. The plan job
  runs `pipelines/scripts/contracts.sh plan`: for every `<env>/access-contracts/*.tfvars`
  (`*.tfvars.example` never), `terraform init -reconfigure` with its own state key, `plan -lock=false
  -detailed-exitcode` with `common.tfvars` + the contract file, and a JSON copy for the checks. The
  protected-delete guard and a run summary run per contract; the saved plans and `changed.txt` (the
  contracts with changes) are published as one artifact.
- The apply deployment job (`aigw-<env>`, approval on prod) runs `contracts.sh apply`, which applies each
  saved plan listed in `changed.txt`. It runs only on the apply branch and only when a contract changed.
- Contract file names must be lowercase letters, digits and hyphens; anything else fails the plan.
- The plan and apply identities, the backend settings (`BACKEND_*` from `vg-aigw-<env>`) and
  `TF_VAR_subscription_id` are the same as for the stacks; the script repeats the shared init step's
  `-backend-config` flags because the key changes inside the loop.

### Consequences

- Good: A contract merged in the config repository is planned and applied by the next run that the push
  triggers; no gateway-code change, as ADR-0001 intends.
- Good: Two jobs however many contracts there are, and one approval for all of them on prod.
- Bad: Removing a contract file leaves its state and resources; offboard by destroying that one contract
  first (`task destroy ENV=<env> STACK=access-contracts STATE_KEY=access-contracts/<use-case>.tfstate
  VAR_FILE=<config>/<env>/access-contracts/<use-case>.tfvars`), then remove the file. The pipeline's
  `action: destroy` removes the whole environment, not one contract.
- Bad: One contract that fails to plan fails the stage for all of them.
- Rejected: a template file in the config repository would let a repository that app teams submit to
  change the pipeline's YAML.
