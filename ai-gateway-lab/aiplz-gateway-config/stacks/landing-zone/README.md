# stacks/landing-zone

One agent workload's landing zone in one environment, from `onboarding/<env>/landing-zones/<landing_zone>.yaml`
(aiplz-platform ADR-052). State `<env>/landing-zones/<landing_zone>.tfstate`; var file
`environments/<env>/landing-zone.tfvars`; the pipeline sets `TF_VAR_landing_zone_file` to the file's absolute path.
Calls `modules/landing-zone-attachment`: both peering sides, the landing zone VNet's links to
`privatelink.azure-api.net` and `privatelink.vaultcore.azure.net`, and the A record of the landing zone's Key Vault
(ADR-053), **once per landing zone**, however many agents run in it. The agents are admitted by their
own files and states (`stacks/onboarding`, the `app-<app>` fragment only), so two agents on one VNet never create two
peerings. Pipelines apply every landing-zone state before the agents' states, and destroy a removed landing zone's
state last, after its agents' states (ADR-037).

- **Validates the file** (preconditions, same rules as `onboarding/landing-zone.schema.json`): mapping with known keys
  only, file name = `landing_zone` (a workload code: 2-6 lowercase letters or digits), folder above `landing-zones/` =
  `env` = the environment, `owner_group` a group name (the workload's one owner), `data_boundary` `phi` or `non-phi`,
  `network.vnet_id` a VNet in this subscription, and no other landing-zone file of the environment naming the same VNet.
- **Checks the VNet** (postconditions on its lookup): inside `allowed_app_address_space` (nsg-pe admits only that
  block) and not overlapping the hub.
- **Finds the Key Vault's endpoint** by name (aiplz-platform naming, `landing_zone`): `pe-kv-agent-<landing_zone>-<env>`
  must be approved and have an IP, else the plan fails (apply the workload's landing zone first).
- **Refuses a detach its agents would not survive**: if the file has been deleted while an agent file of the
  environment (`onboarding/<env>/*.yaml`) still names the landing zone, the `landing_zone_file` variable's rule fails
  every plan, destroy plans included. Offboard (or move) the agents first.
- **Offboarding**: if the file has been deleted and no agent names it, the plan removes everything this state owns
  (with a warning), so the pipeline may run `apply` or `destroy` for orphan states.

The agents' rules that read this file (its `owner_group` and `data_boundary`: one owner per workload; highly_confidential
agents only in a `phi` landing zone, every other classification only in a `non-phi` one) are enforced by
`stacks/onboarding` and `scripts/check_onboarding.py`.

Needs: the landing zone's VNet with Network Contributor for the apply identity and its Key Vault's private endpoint (the
workload's first apply, aiplz-platform `modules/agent-landing-zone`), the hub VNet and both DNS zones (platform network
stack). Identity: `id-aiplz-gwcfg-apply-<env>` (Network Contributor on hub and landing zone VNets, Private DNS Zone
Contributor on both zones).

Tests: `tests/landing-zone.tftest.hcl`, one fixture per rule under `tests/fixtures/<case>/<env>/landing-zones`, and the
case two agents in one landing zone (`two-agents`: one peering per direction).

<!-- BEGIN_TF_DOCS -->
## Requirements

| Name | Version |
|------|---------|
| terraform | >= 1.11, < 2.0 |
| azurerm | ~> 5.15 |
| azapi | ~> 2.14 |
| time | ~> 0.14 |

## Modules

| Name | Source |
|------|--------|
| attachment | ../../modules/landing-zone-attachment |
| landing_zone_naming | git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/naming?ref=v1.0.0 |
| naming | git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/naming?ref=v1.0.0 |

## Resources

| Name | Type |
|------|------|
| terraform_data.landing_zone_contract | resource |
| [azurerm_private_dns_zone.apim](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/data-sources/private_dns_zone) | data source |
| [azurerm_private_dns_zone.key_vault](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/data-sources/private_dns_zone) | data source |
| [azurerm_private_endpoint_connection.key_vault](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/data-sources/private_endpoint_connection) | data source |
| [azurerm_virtual_network.hub](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/data-sources/virtual_network) | data source |
| [azurerm_virtual_network.landing_zone](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/data-sources/virtual_network) | data source |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| allowed_app_address_space | The environment's address block (data.py NET: dev 10.60.0.0/20, prod 10.60.16.0/20). nsg-pe admits landing zone traffic from this block only, so a VNet outside it could peer but never reach the gateway. | `string` | n/a | yes |
| environment | dev or prod. | `string` | n/a | yes |
| landing_zone_file | Path to onboarding/<env>/landing-zones/<landing_zone>.yaml (the pipelines pass the absolute path as<br/>TF_VAR_landing_zone_file). If the file has been deleted, this root plans the removal of everything its state owns<br/>(offboarding, ADR-037), unless an agent file of the environment still names the landing zone (ADR-052). | `string` | n/a | yes |
| subscription_id | Subscription of the lab (sub-platform). Also seeds the naming suffix. | `string` | n/a | yes |
| tenant_id | Entra tenant of the lab. | `string` | n/a | yes |
| extra_tags | Tags added to every taggable resource. The lab's required tags (workload, env, owner, repo, managed_by, data_classification, cost_center) cannot be overridden. | `map(string)` | `{}` | no |
| location | Azure region (programmatic name). | `string` | `"eastus2"` | no |
| name_suffix | Override of the naming suffix of globally unique names. Null = derived from subscription_id (naming module). | `string` | `null` | no |

## Outputs

| Name | Description |
|------|-------------|
| data_boundary | Which side of the PHI boundary the landing zone is on (phi or non-phi, ADR-052); null when offboarding. |
| dns_zone_link_id | ID of the landing zone VNet's link to privatelink.azure-api.net (null when offboarding). |
| key_vault_dns | The landing zone VNet's link to privatelink.vaultcore.azure.net and its Key Vault's record there (ADR-053; null when offboarding). |
| landing_zone | The landing zone's workload code (= file name). |
| names | Names of the peerings and the DNS link (null when offboarding). |
| offboarding | True when the landing-zone file is gone and this state is being emptied. |
| owner_group | The workload's owner group, which every agent file naming this landing zone must repeat (ADR-052); null when offboarding. |
| peering_ids | Hub-to-landing-zone and landing-zone-to-hub peering IDs (null when offboarding). |
| vnet_id | The attached VNet (null when offboarding or for an invalid file). |
<!-- END_TF_DOCS -->
