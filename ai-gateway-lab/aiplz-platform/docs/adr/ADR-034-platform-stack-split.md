# ADR-034: Platform stacks: governance, network, monitoring, identity, ai-services, gateway

- Status: Accepted (2026-11-29)
- Repository: aiplz-platform (`stacks/`)

## Context

The platform must be destroyed in part every night (only the gateway, ADR-025) and rebuilt in minutes, applied by
pipelines with saved plans and approvals, and found by other repositories by name. One big root would make lab-down
a targeted destroy (fragile) and every change a plan of everything. AI Citadel splits its platform into ordered
stacks (`identity → network → … → platform`) with one state each and no remote state.

## Decision

Six root configurations, each with its own state in `tfstate-platform`:

| Stack | State | Owns | Life |
|---|---|---|---|
| governance | `shared/governance.tfstate` | ADR-036 policy assignments, budget | always |
| network | `<env>/network.tfstate` | hub VNet, subnets, NSGs, ASGs, private DNS zones + hub links, gateway-config's network grants; optional: snet-func and nsg-func, the Event Hubs ASG, rules and zone (ADR-051), the de-identification ASG and nsg-pe rule (ADR-048) | always |
| monitoring | `<env>/monitoring.tfstate` | Log Analytics, App Insights, showback workbook; optional: the usage pipeline (Event Hubs and its private endpoint, usage ledger function, DCE, DCR, `AiplzUsage_CL`, ADR-051) | always |
| identity | `<env>/identity.tfstate` | the gateway's Entra app `app-aigw-<env>` | always (**new, not in the design**) |
| ai-services | `<env>/ai-services.tfstate` | Foundry account, deployments, private endpoint; optional: the de-identification service, its private endpoint and private DNS zone (ADR-048) | always |
| gateway | `<env>/gateway.tfstate` | APIM, its private endpoint, telemetry, roles, named values; optional: the usage logger `usage-eventhub-logger` and its sender role (ADR-051) | **lab-up / lab-down** |

Order per environment: network → monitoring → identity → ai-services → gateway (governance first, once). Every
environment-scoped stack has the identical `variables.common.tf` and `naming.tf`; resource groups come from
bootstrap and are read with data sources.

The identity stack is separate because the gateway's Entra app must outlive lab-down: its client ID is the audience
in every app's tokens, its identifier URI is what apps request, and onboarding files never change when the gateway
is rebuilt. It also isolates the only stack that needs Microsoft Graph rights.

## Consequences

- Good: lab-down is a plain destroy of one state (`stacks/gateway`), quick and safe; nothing else is touched.
- Good: small plans, small blast radius per change; each stack's tests cover its own composition.
- Good: Graph permissions are needed by one stack only (plus `Application.Read.All` for the gateway's lookup).
- Bad: six pipeline stages per environment and a fixed order; a missing upstream resource fails the plan of the next
  stack (by design: a lookup by name is the ordering check).

## Alternatives considered

- One platform root with a `gateway_enabled` toggle: lab-down becomes an apply with a toggle that also refreshes
  everything else; a mistake there can touch the network or Foundry.
- Gateway app inside the gateway stack: recreated nightly with a new client ID, breaking every app's audience.
- Citadel's exact split (`app-hosting`, `platform` with Key Vault, Redis, Event Hub): out of the lab's scope.

## Production alternative

The same split, with the network stack moving into the connectivity subscription's vending process and governance
into the management-group hierarchy (ALZ policies), each with its own pipeline and approvers.

## Related

ADR-025 · ADR-029 · ADR-035 · brief §5.11 · citadel.md §1, §9.
