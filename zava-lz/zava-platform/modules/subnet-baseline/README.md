# subnet-baseline

A subnet with its own network security group and, normally, the route table vending created for the spoke
(platform ADR-0055, ADR-0082, ADR-0257). Wraps Azure Verified Modules (AzAPI):
`avm-res-network-networksecuritygroup` 0.6.0 and the subnet submodule of `avm-res-network-virtualnetwork` 0.23.0.

```hcl
module "snet_apim" {
  source = "git::https://dev.azure.com/<org>/zava/_git/zava-platform//modules/subnet-baseline?ref=modules/subnet-baseline/v1.0.0"

  name               = "snet-aigw-dev-eus2-001-apim"
  virtual_network_id = data.azapi_resource.spoke.id   # vnet-aigw-dev-eus2-001
  address_prefix     = "10.100.64.0/24"
  location           = "eastus2"
  route_table_id     = data.azapi_resource.route_table.id  # rt-aigw-dev-eus2-001

  network_security_group = {
    resource_group_id = "/subscriptions/<id>/resourceGroups/rg-aigw-dev-eus2-001" # optional
    security_rules    = { /* AVM NSG rule objects */ }
  }

  tags = module.tags.tags
}
```

| Input | Default | Notes |
|---|---|---|
| `name`, `virtual_network_id`, `address_prefix`, `location` | — | |
| `network_security_group` | `{}` | `name` (default: subnet name with `snet-` → `nsg-`), `resource_group_id` (default: the VNet's), `security_rules` |
| `route_table_id` | `null` | the vended `rt-<wl>-<env>-eus2-001` sends 0.0.0.0/0 to the hub firewall |
| `delegation` | `null` | e.g. `Microsoft.App/environments` |
| `service_endpoints` | `null` | prefer private endpoints |
| `private_endpoint_network_policies` | `Enabled` | NSG and route table apply to private endpoints |
| `default_outbound_access_enabled` | `false` | egress goes through the firewall |
| `tags`, `enable_telemetry` | `null`, `true` | |

Outputs: `subnet_id`, `subnet_name`, `address_prefix`, `network_security_group_id`,
`network_security_group_name`, `network_security_group_resource_group_id`, `route_table_id`.

Rights: write on the VNet's subnets and on the NSG's resource group, plus `routeTables/join/action` on the
route table — vending gives landing-zone apply identities Network Contributor on the spoke resource group.
Providers: azapi, modtm, random, time as ranges (platform ADR-0255).

## Tests

```bash
terraform init -backend=false
terraform test   # 6 runs, mocked providers
```
