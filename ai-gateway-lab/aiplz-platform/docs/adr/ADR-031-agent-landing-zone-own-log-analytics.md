# ADR-031: Each agent landing zone keeps its own Log Analytics workspace

- Status: Accepted (2026-11-29)
- Repository: aiplz-platform (`modules/agent-landing-zone`)
- Amended by: ADR-049 (2026-12-05): the template owns the telemetry contract
- Amended by: ADR-050 (2026-12-07): the template has an optional Foundry project (`foundry_setup`; it needs the azapi
  provider in the consumer); the project is not connected to App Insights by default, because Foundry's server-side
  traces hold message content in clear text
- Amended by: ADR-052 (2026-12-08): one landing zone per agent workload hosts several agents. The template takes
  `workload_code` and an `agents` map (`kind` container or foundry, `code`, `models`); the workspace, the Container
  Apps environment, the probe identity and the telemetry contract exist once per landing zone, each container agent
  gets its own identity with Monitoring Metrics Publisher, and the Foundry resource is created once, with a project per
  Foundry agent (`foundry`, `foundry_setup`)
- Amended by: ADR-053 (2026-12-09): the template also creates one Key Vault per landing zone for its agents' gateway
  keys (RBAC, public access off, purge protection, a private endpoint in `snet-pe` whose DNS record gateway-config
  writes) and outputs, per container agent, the versionless URI of its key's secret (`gateway_key_secret_uri`). The
  template no longer creates the Foundry project's gateway connection: the project's onboarding state does

## Context

The internal Container Apps environment of an agent landing zone sends console and system logs somewhere. In azurerm
v5 that needs `logs_destination = "log-analytics"` and a workspace ID, and Container Apps authenticates to that
workspace with its shared key. The platform workspace `log-aiplz-<env>-eus2` lives in the platform's monitoring
resource group and has shared-key access off. Sending the landing zone's environment there would need the workload's apply
identity to read the platform workspace's keys (a cross-scope right on a resource it does not own) and would turn
local authentication back on for the platform workspace.

## Decision

The template creates a workspace per landing zone, `log-agent-<workload>-<env>-eus2` (PerGB2018, 30 days by default),
in the landing zone's own resource group, and points the Container Apps environment, which every container agent of
the workload shares, at it. Application telemetry (OpenTelemetry traces, exceptions, dependency calls) still goes to
the platform App Insights `appi-aiplz-<env>-eus2`, with each agent identity's Entra token.

The template owns that telemetry contract (ADR-049): it takes the platform App Insights as an input, grants each
container agent's identity Monitoring Metrics Publisher on it, and outputs `telemetry_env`, the environment every container sets
(`APPLICATIONINSIGHTS_CONNECTION_STRING`, `ENABLE_INSTRUMENTATION=true`, `ENABLE_SENSITIVE_DATA=false`,
`OTEL_RESOURCE_ATTRIBUTES` with the environment and the landing zone; `OTEL_SERVICE_NAME` stays with the container).
Every agent is therefore traced by default, without message content in its own spans.

## Consequences

- Good: the workload's apply identity needs no rights outside its resource group for logs; the platform workspace keeps
  shared keys off; a workload's console logs stay in its own scope (and are deleted with it).
- Good: the platform still sees what matters across agents: gateway logs and token metrics come from APIM, and every
  agent's traces arrive in the platform App Insights through the template's telemetry contract.
- Bad: two places to look (gateway and agent telemetry in the platform; container logs in the landing zone's
  workspace, one per workload, where each agent's logs carry its Container App or job name).
- Bad: the landing zone's workspace keeps shared-key access on, because Container Apps' `log-analytics` destination
  uses the key to send the console logs (`ContainerAppConsoleLogs_CL`, which the smoke job reads).

## Alternatives considered

- Container Apps logs to the platform workspace: cross-scope key read, local auth on the platform workspace.
- `logs_destination = "azure-monitor"` with a diagnostic setting to the platform workspace: needs a Log Analytics
  Contributor-type right on the platform workspace for the workload's identity; rejected for the same scope reason.
- No log destination (stream only): no history for troubleshooting the smoke test job.

## Production alternative

A central workspace per landing-zone subscription (or per region) fed by diagnostic settings that Azure Policy
deploys (DeployIfNotExists), behind an Azure Monitor Private Link Scope, with resource-context access control.

## Related

Brief §5.7 · ADR-013 (lab compromises) · ADR-030 (pipeline identity rights) · ADR-049 (tracing by default) · ADR-052
(one landing zone per agent workload) · guide pages 07 and 10.
