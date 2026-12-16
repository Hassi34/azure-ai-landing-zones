# ADR-0157: Optional components and guards in the agent landing zone template

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | ai-platform ADR-0019 / ADR-0034: Container Apps and Durable Task Scheduler<br>ai-platform ADR-0024: web grounding only for non-PHI<br>platform ADR-0059: enable_* toggles |

## Context and problem statement

Some components are needed by only some workloads and cost money when idle.

## Considered options

- **enable_* toggles with plan-time guards** (chosen)
- **Always-on components**

## Decision outcome

Chosen option: **enable_* toggles with plan-time guards**.

| Toggle | Default | Creates | Guard |
|---|---|---|---|
| `enable_container_apps` | off | Container Apps environment (Consumption profile, VNet-integrated, public access off, private endpoint) + workload identity `id-<wl>-<env>-eus2-001` | — |
| `enable_durable_task_scheduler` | off | scheduler (Consumption) + task hubs + private endpoint; workload identity gets Durable Task Data Contributor | fails unless Container Apps is on (ai-platform ADR-0034) |
| `enable_postgresql` | off | Flexible Server B1ms, Entra-only, private endpoint | needs an Entra administrator (group) |
| `enable_grounding_with_bing` | off | Bing grounding resource + account connection | fails when `tags.data_classification = PHI` (Corp-PHI also denies it by policy) |
| `acr_tasks_agent_pool.enabled` | on | agent pool + its /27 | — |

The Container Apps environment, Durable Task Scheduler and Bing resource are raw AzAPI: the AVM Container
Apps module reads workspace keys through an ephemeral resource, which mock-provider tests cannot run, and the
other two have no AVM module. The Bing key is read with a data source and is in state as a sensitive value
(acceptable for non-PHI landing zones only).

### Consequences

- Good: Idle workloads pay nothing for workflow, database or web grounding; misconfiguration fails at plan.
- Bad: Container Apps with a private endpoint and `internal = false` is mock-tested only.
