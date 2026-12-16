# vending/modules/landing-zone

Internal module of [vending](../../README.md): everything for one landing zone (one subscription), from a
typed definition plus platform values the root resolved by name.

| File | Creates |
|---|---|
| `main.subscription.tf` | resource-provider registration (first), then `Azure/avm-ptn-alz-sub-vending/azure` 0.3.4 in existing-subscription mode: display name, tags, management group, resource groups, spokes + hub peering, route tables, identities and role assignments (platform ADR-0250, ADR-0253, ADR-0260) |
| `main.rbac.tf` | group and pipeline-identity role assignments (platform ADR-0258) |
| `main.state.tf` | state account (AVM storage 0.11.0) with a container per environment; federated credentials (platform ADR-0254) |
| `main.azuredevops.tf` | service connections, environments, prod approval, variable groups |
| `main.budget.tf` | `../../../modules/budget` (platform ADR-0256) |
| `main.naming.tf` | names and tags from `../../../modules/naming` and `../../../modules/tags` (platform ADR-0252) |

Inputs: `landing_zone` (the definition), `network` (hub VNet ID, firewall IP, DNS servers, pool IDs),
`group_object_ids`, `azure_devops` (project ID, approver IDs), `cost_alert_emails`, `resource_providers`,
`tenant_id`, `location`. Outputs: `subscription`, `resource_groups`, `spokes`, `state_backends`,
`identities`, `azure_devops`, `budget_id`.

Providers are declared as ranges (platform ADR-0255); the vending root pins them.

## Tests

```bash
terraform init -backend=false
terraform test   # 8 runs, mocked providers
```
