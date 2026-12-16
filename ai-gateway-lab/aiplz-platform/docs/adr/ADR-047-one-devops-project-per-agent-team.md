# ADR-047: One Azure DevOps project per agent workload (workload vending)

- Status: Accepted (2026-12-01)
- Repository: aiplz-platform (`bootstrap/`, `pipelines/lab-up.yml`, `pipelines/lab-down.yml`, the shared templates);
  agent-staff-assistant (`pipelines/*-up.yml`, `*-down.yml`)
- Amended (2026-12-07): a team's landing zone may hold a Foundry project (ADR-050); its apply identity may additionally
  assign the standard setup's store roles (Cosmos DB Operator, Storage Blob Data Contributor, Search Index Data
  Contributor, Search Service Contributor) and still no Cognitive Services role
- Amended (2026-12-08, ADR-052): the vending unit is the agent **workload** (one owner, one data and compliance scope,
  one lifecycle), not the agent: `agent_workloads` (key = workload code) vends one project, one workload repository
  that may hold several agents, and one landing zone per environment; a new agent of an existing workload needs no
  vending
- Amended (2026-12-16, ADR-054): the shared templates and scripts are read from aiplz-platform's protected branch
  `release/v1`, not the tag `v1.0.0` (prod's branch check verifies every repository a run uses and refuses a tag);
  the Terraform modules keep the tag

## Context

ADR-002 splits the code into repositories by persona; it does not say how they map to Azure DevOps projects. In a
hospital each agent team is a separate unit with its own people and change process. If every team worked in the
platform team's project, every team would see (and with project rights could change) every other team's pipelines,
connections and approvals, the platform's variable groups would carry every team's connection IDs, and a new team
would mean editing the bootstrap, lab-up, lab-down and the templates. The platform team's work should not grow with
the number of teams.

## Decision

- **Projects**: the platform team's project `ai-platform` holds aiplz-platform and aiplz-gateway-config, their
  pipelines, lab-up and lab-down. Each agent workload gets its own project, vended by the bootstrap; the first is
  `agent-sta` (agent-staff-assistant).
- **Workload vending** (ADR-052): the bootstrap takes `agent_workloads` (key = workload code: repository name,
  developers group, optional project name and branch-policy switch) and gives each agent workload an Azure DevOps
  project `agent-<code>` with its repository (which holds every agent of the workload), 4 service connections,
  2 environments (prod approval: the team + platform engineers), variable groups with the same names as everywhere
  (`vg-aiplz-common`, `-dev`, `-prod`), pipelines `<repo>-ci`, `-cd`, `-up`, `-down`, and in Azure its resource
  groups (one landing zone per environment), registry (one repository per container agent), pipeline identities, roles
  and state container. A new workload is one map entry plus its repository content: no platform template changes; a
  new agent of an existing workload is an entry in that repository's `agents` map. Its `branch_policies` switch stays
  false until the first push into its empty repository, while the rest of a running lab stays protected.
- **The platform project knows no agent.** lab-up brings up platform and gateway-config and proves the gateway's
  access from outside (`lab_prove_<env>`: T2, the internet gets 403 on `/openai`; T9, public access matches
  `foundry_agents_enabled`, ADR-050); each agent project's `<repo>-up` has two pipeline resources on lab-up (stage filters
  `lab_prove_dev` / `lab_prove_prod`) and picks its environment from `Resources.TriggeringAlias`. lab-down tears down
  gateway-config and the gateway at 02:00 UTC; each `<repo>-down` turns its runtime off at 01:30 UTC, before it.
- **Cross-project access stays narrow.** The bootstrap sets every project's pipeline settings at their strictest:
  job authorization scope limited to the project and to referenced repositories, no queue-time variables, no public
  metadata or badges. An agent project's build identity, *agent-&lt;code&gt; Build Service*, is added to the platform
  project's Readers — what Microsoft documents for a project reading another project — so it can check out
  aiplz-platform, fetch module sources and see lab-up. The repository resource is authorised per pipeline across
  projects (`pipeline_project_id`).
- **Templates accept any team**: `repository` = `agent-<name>`, `identity` = `AGENT_<CODE>`; since YAML parameters
  cannot match patterns, `steps/checkout.yml` and `steps/azure-cli.yml` fail the job for anything else.

## Consequences

- Good: teams are isolated (people, approvals, connections, run history); a team's pipelines cannot use another
  team's connections or environments, not even by authorisation mistake (preconditions in the bootstrap).
- Good: adding a workload adds objects only; the tests prove that a second workload changes no platform object.
- Good: lab-up does the same work whatever the number of workloads, and gateway-config is applied before any agent
  comes up, so the smoke tests of each `-up` meet an attached gateway.
- Bad: one more moving part between projects (the pipeline trigger and the build identity's read rights); an agent
  that fails to come up fails its own `-up` run in its own project, not lab-up.
- Bad: lab-down does not wait for the agents; if a `-down` fails, the workload's runtime stays on until the next
  night (its gateway is gone, so it only costs, it cannot be reached).
- verify on the first deployment: lab-up's `lab_prove_<env>` starts exactly one `<repo>-up` run across projects and
  `Resources.TriggeringAlias` picks its environment; the build identity exists right after the project is created
  and, as a platform Reader, can read aiplz-platform and lab-up; the PAT scopes of the bootstrap README may set the
  pipeline settings.

## Alternatives considered

- One project for the platform and every team, with folders and per-pipeline permissions: no real isolation
  (project-level Contributors, shared variable group names, approvals visible to all), and lab-up/lab-down grow with
  every team.
- Widening the job authorization scope to the organisation: simpler cross-project reads, but every pipeline could
  then read every repository of the organisation (Microsoft recommends against it).
- Copying the templates into each agent repository: no cross-project read, but no single, released template either.

## Production alternative

A subscription per agent workload's landing zone (true subscription vending, ADR-052), the project created by the
same vending request,
a dedicated read-only service principal or Entra workload identity instead of the build identity for template
reads, and protected release branches for the templates (the lab does this too since ADR-054).

## Related

ADR-002 · ADR-022 · ADR-025 · ADR-026 · ADR-028 · ADR-029 · ADR-030 · ADR-052 · Learn: "Understand job access tokens",
"Configure pipeline triggers", "resources.pipelines.pipeline", "Deployment jobs".
