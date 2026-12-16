# ADR-052: One landing zone per agent workload; several agents per landing zone

- Status: Accepted (2026-12-08)
- Repository: aiplz-platform (`bootstrap/` `agent_workloads`, `modules/naming` `landing_zone` and `agents`,
  `modules/agent-landing-zone` `agents`, `scripts/` image tags, smoke jobs and orphan listing,
  `pipelines/templates/jobs/container-app-job.yml`, lab-up's gateway-config chain); aiplz-gateway-config (landing-zone
  attachment files, `stacks/landing-zone`, `modules/landing-zone-attachment`, agent files referencing their landing
  zone, the PHI-boundary rule); agent-staff-assistant (`agents/<name>/`, `infra/agents.tf`, pipelines per agent)
- Builds on: ADR-015 (hub and spoke, peering through onboarding), ADR-019 (address plan), ADR-031 (the template),
  ADR-047 (one Azure DevOps project per team), ADR-049 (tracing by default), ADR-050 (Foundry prompt agents),
  aiplz-gateway-config ADR-037 (one state per onboarding file) and ADR-048 (data classification)
- Amends: ADR-047 (the vending unit is the workload), ADR-031 and ADR-050 (the template's `agents` map and one
  Foundry resource per landing zone), aiplz-gateway-config ADR-037 (the network attachment is per landing zone)

## Context

A landing zone per agent gives every agent its own VNet, peering, DNS link, Container Apps environment, Log Analytics
workspace, Azure DevOps project and, for Foundry agents, its own Foundry resource. A hospital department rarely runs
one agent: HR wants a leave planner, a policy assistant and a rota helper, built by the same team, on the same data,
under the same approvals. One landing zone each multiplies VNets (a /22 of the address plan per agent), peerings,
environments, workspaces, projects and pipelines without isolating anything that matters, because the same team and
the same data sit behind all of them.

What Microsoft's guidance says (checked 2026-12-08):

- Cloud Adoption Framework, landing zones: "Each workload has a single workload landing zone"
  (learn.microsoft.com/azure/cloud-adoption-framework/ready/landing-zone/). CAF for AI agents: "Agent resources
  should reside in workload landing zone subscriptions" (…/scenarios/ai/ai-agents/architecture-governance).
- CAF subscription vending product lines (…/ready/landing-zone/design-area/subscription-vending-product-lines): a
  "shared application portfolio" lets one owner host several small applications in one landing zone, but "Don't
  share subscriptions with workload teams from different business units or departments."
- Architecture Center, the Foundry baseline in an application landing zone: one Foundry resource per workload.
  Foundry planning (learn.microsoft.com/azure/foundry/concepts/planning): production isolation is the default,
  "typically one project per use case", and many agents per project is normal. Each Foundry resource that is injected
  into a VNet needs its own agent subnet, so one Foundry resource per workload also keeps that to one subnet.
- Microsoft's agent-landing-zone repository (docs/adr/ADR-0017-custom-app-definition.md): one application per
  environment, which may publish several agents.

The core fact: **a landing zone belongs to a workload, not to an agent.** A workload is one owner, one data and
compliance scope and one lifecycle; it may hold several agents. Like a hospital ward: one ward, one ward manager, one
set of door badges and one clinical scope, with several staff working in it, each with their own badge. HR and
Finance are two wards; two HR assistants are two people in the same ward.

```
workload sta (owner grp-agent-sta-devs, non-phi)          landing zone vnet-agent-sta-<env>  ── one peering ──► hub
  ├─ staff-assistant  container  id-agent-sta-asst-<env>   ─┐                                ── one DNS link
  ├─ leave-planner    container  id-agent-sta-leave-<env>  ─┼─ each its own gateway caller (onboarding file, limits,
  └─ policy-helper    foundry    proj-agent-sta-help-<env> ─┘   models, data protection)
```

## Decision

- **The unit is the workload.** One entry of `agent_workloads` in the bootstrap (key = workload code, 2-6 characters)
  vends one Azure DevOps project, one workload repository (with its `-ci`, `-cd`, `-up`, `-down` pipelines), its
  resource groups, registry, pipeline identities and state container, and the workload deploys one landing zone per
  environment. A new agent of an existing workload needs no vending: it is an entry in the workload's `agents` map.
- **Hard boundaries: never in one landing zone**
  - agents of different departments or owners (each workload has one owner group; aiplz-gateway-config refuses an
    agent file whose owner differs from its landing zone's);
  - PHI with non-PHI: a landing zone declares `data_boundary: phi | non-phi`, and an agent's data classification must
    be on the same side (highly_confidential ⇔ phi). The workload's infra refuses the mix before anything is built;
    aiplz-gateway-config refuses it in CI and in Terraform;
  - internet-facing with internal agents (the lab has internal agents only; an internet-facing agent is another
    workload with its own ingress design).
- **The template's contract** (`modules/agent-landing-zone`): `workload_code` and an `agents` map keyed by agent name
  (= onboarding file name), each `{ kind = container | foundry, code, models }`. Once per landing zone: VNet, subnets,
  NSGs, Network Contributor for the attachment, Log Analytics workspace, Container Apps environment, probe identity,
  the telemetry contract and, with a Foundry agent, one Foundry resource (and, for the standard setup, one set of
  stores its projects share). Per agent: a container agent's user-assigned identity with AcrPull and Monitoring
  Metrics Publisher; a Foundry agent's project (system-assigned identity) with its connection to the gateway. Output
  `agents` gives each agent's gateway caller (`principal_id`) and names.
- **Names**: landing-zone names keep the workload code (`vnet-agent-sta-dev-eus2`); per-agent names add a 2-8
  character agent code (`ca-agent-sta-asst-dev`, `caj-agent-sta-asst-test-dev`, `id-agent-sta-asst-dev-eus2`,
  `proj-agent-sta-fdry-dev`). Workload code plus agent code hold 11 characters at most, so the longest name,
  `caj-agent-<workload>-<agent>-test-prod`, fits the 32 characters of a Container Apps name; `probe` is reserved.
- **Gateway onboarding separates the network from the callers** (aiplz-gateway-config ADR-037): one landing-zone
  attachment file per landing zone (`onboarding/<env>/landing-zones/<workload>.yaml`: VNet, owner, PHI boundary), in
  its own state, creates the peerings and the DNS link once; one onboarding file per agent references its landing zone
  and holds the agent's callers, models, limits and data protection. Two agents on one VNet can never create two
  peerings. CD order: landing-zone states → agent states → APIs → removed agents → removed landing zones; deleting a
  landing-zone file while an agent still references it is refused.
- **The workload repository is a monorepo of agents** (as the agent-landing-zone repository's one application with
  several agents): `agents/<name>/` per container agent (code, Dockerfile, unit tests, smoke package), `infra/` with the
  landing zone once and one Container App and smoke-test job per container agent. Its pipelines build one image per
  container agent, deploy them all in one Terraform state, run each agent's smoke job and promote each agent's digest
  on its own green smoke test.

## Consequences

- Good: fewer VNets, peerings, DNS links, Container Apps environments, workspaces, Foundry resources, projects and
  pipelines: the address plan and the platform team's work grow with workloads, not with agents.
- Good: a new agent of an existing workload is a reviewed change in its own repository plus one onboarding file; no
  bootstrap run, no new network attachment.
- Good: the gateway still sees every agent as a separate caller: each has its own identity, onboarding file, model
  allow-list, token limit, data protection, token metrics and usage events.
- Bad: a shared blast radius inside a workload: the agents share the VNet, the Container Apps environment, the
  workspace, the deployment state and pipeline, and the workload's apply identity. A broken apply or a noisy agent
  affects its siblings; the boundaries above keep that inside one owner and one data scope.
- Bad: the pipelines' agent list is compile-time YAML (one image, smoke job and promotion per entry) and cannot be read
  from the Terraform map; a test in the workload repository keeps the infra map, the pipeline lists and the
  `agents/<name>/` folders in step.
- Bad: names grow by an agent code, so a workload code and agent code must stay short (11 characters together).

## Production requirements

- A subscription per workload landing zone (true subscription vending, CAF), the workload's owner and data scope
  recorded on the subscription, and Azure Policy assignments by data boundary (PHI landing zones in their own
  management group).
- Per-agent cost: the `agent` tag on per-agent resources and the gateway's per-agent token metrics and usage events;
  shared landing-zone costs split by the workload's own rule.
- A workload whose agents need different change processes or approvers is split into two workloads.

## Alternatives considered

- **One landing zone per agent**: strongest isolation per agent, but it multiplies networks,
  peerings and projects without separating owners or data, and CAF ties landing zones to workloads, not components.
- **One landing zone per department**: fewer landing zones still, but it mixes PHI and non-PHI agents and unrelated
  lifecycles of one department, which CAF's product lines and the PHI boundary forbid.
- **Shared multi-tenant agent hosting** (one platform-run environment for every team's agents): cheapest, but it
  mixes owners, departments and data scopes in one blast radius and makes the platform team operate every agent.

## Related

ADR-015 · ADR-019 · ADR-031 · ADR-047 · ADR-049 · ADR-050 · aiplz-gateway-config ADR-037, ADR-048 · guide pages 02,
07, 08, 12 and 15 · Learn: CAF landing zones, CAF AI agents architecture and governance, subscription vending product
lines, Foundry baseline in an application landing zone, Foundry planning · agent-landing-zone ADR-0017.
