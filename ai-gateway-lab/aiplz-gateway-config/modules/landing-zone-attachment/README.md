# landing-zone-attachment

The network attachment of **one agent landing zone** to the gateway of one environment (ADR-037, aiplz-platform
ADR-052), once per landing zone however many agents it hosts:

| Object | Name | Where |
|---|---|---|
| Peering hub to landing zone | `peer-hub-to-agent-<landing_zone>` | hub VNet (`rg-aiplz-net-<env>-eus2`) |
| Peering landing zone to hub | `peer-agent-<landing_zone>-to-hub` | landing zone VNet (resource group from its ID) |
| DNS zone link | `link-agent-<landing_zone>` | `privatelink.azure-api.net` of the environment |
| DNS zone link | `link-agent-<landing_zone>` | `privatelink.vaultcore.azure.net` of the environment (ADR-053) |
| DNS A record | the landing zone Key Vault's name, its private endpoint's IP | `privatelink.vaultcore.azure.net` |

Names follow the workload code, as the landing zone's own names do (`vnet-agent-<code>-<env>-<region>`), never an
agent's name: every agent of the workload is admitted by its own fragment (`modules/app-onboarding`), so two agents on
one VNet never create a second peering. Peerings allow VNet access only (no forwarded traffic, no gateway transit), so
landing zones never see each other (peering is not transitive, ADR-015). Each side re-syncs when the other VNet's
address space changes.

The landing zone's Key Vault (aiplz-platform `modules/agent-landing-zone`, ADR-053) has a private endpoint without a DNS
zone group: the zone lives in the hub, so this attachment links it to the landing zone's VNet and writes the vault's
record, and the workload team needs no right on the hub's DNS. Its agents then reach their gateway keys privately.

Rights needed by the applying identity: Network Contributor on the hub VNet and on the landing zone VNet (the agent
landing zone template grants the latter to `id-aiplz-gwcfg-apply-<env>`), Private DNS Zone Contributor on both zones.

Used by `stacks/landing-zone`. Tests: `tests/landing_zone_attachment.tftest.hcl`.

<!-- BEGIN_TF_DOCS -->
## Requirements

| Name | Version |
|------|---------|
| terraform | >= 1.11, < 2.0 |
| azurerm | ~> 5.15 |

## Resources

| Name | Type |
|------|------|
| [azurerm_private_dns_a_record.key_vault](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/private_dns_a_record) | resource |
| [azurerm_private_dns_zone_virtual_network_link.key_vault](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/private_dns_zone_virtual_network_link) | resource |
| [azurerm_private_dns_zone_virtual_network_link.landing_zone](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/private_dns_zone_virtual_network_link) | resource |
| [azurerm_virtual_network_peering.hub_to_landing_zone](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/virtual_network_peering) | resource |
| [azurerm_virtual_network_peering.landing_zone_to_hub](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/virtual_network_peering) | resource |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| hub_virtual_network | The environment's AI hub VNet (aiplz-platform network stack): ID, name, resource group and address space. | `object({ id = string name = string resource_group_name = string address_space = optional(list(string), []) })` | n/a | yes |
| key_vault | The landing zone's Key Vault (aiplz-platform modules/agent-landing-zone, ADR-053): its name, the IP of its private endpoint in the landing zone's snet-pe, and the ID of the environment's privatelink.vaultcore.azure.net zone (hub network resource group). | `object({ name = string private_ip_address = string private_dns_zone_id = string })` | n/a | yes |
| landing_zone | The landing zone's workload code (onboarding/<env>/landing-zones/<landing_zone>.yaml, aiplz-platform modules/naming workload code): names the peerings and the DNS link. | `string` | n/a | yes |
| landing_zone_virtual_network | The landing zone's VNet (the landing-zone file's network.vnet_id) and its address space; its name and resource group are read from the ID. | `object({ id = string address_space = optional(list(string), []) })` | n/a | yes |
| private_dns_zone_id | Resource ID of the environment's privatelink.azure-api.net zone (hub network resource group). | `string` | n/a | yes |
| tags | Tags of the taggable resources (the DNS zone links and the Key Vault record). | `map(string)` | `{}` | no |

## Outputs

| Name | Description |
|------|-------------|
| dns_zone_link_id | Resource ID of the landing zone VNet's link to privatelink.azure-api.net. |
| key_vault_dns | The landing zone VNet's link to privatelink.vaultcore.azure.net and the Key Vault's record in it (ADR-053). |
| names | Names of the objects this module creates: the two peerings and the DNS link (the same name on both zones). |
| peering_ids | Peering resource IDs: hub_to_landing_zone (on the hub VNet) and landing_zone_to_hub (on the landing zone VNet). |
<!-- END_TF_DOCS -->
