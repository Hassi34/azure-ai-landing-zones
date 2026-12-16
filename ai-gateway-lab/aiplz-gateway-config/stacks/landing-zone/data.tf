# Owned by aiplz-platform and found by deterministic name (modules/naming); the landing zone VNet comes from its file.

data "azurerm_virtual_network" "hub" {
  name                = local.names.hub_virtual_network
  resource_group_name = local.names.resource_groups.network
}

data "azurerm_private_dns_zone" "apim" {
  name                = module.naming.private_dns_zones.apim_gateway
  resource_group_name = local.names.resource_groups.network
}

data "azurerm_private_dns_zone" "key_vault" {
  name                = module.naming.private_dns_zones.key_vault
  resource_group_name = local.names.resource_groups.network
}

# The landing zone's own names (aiplz-platform modules/naming with its workload code): its Key Vault and the vault's
# private endpoint, created by the workload's repository (modules/agent-landing-zone, ADR-053). Null for an invalid file.
module "landing_zone_naming" {
  source = "git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/naming?ref=v1.0.0"

  subscription_id = var.subscription_id
  environment     = var.environment
  location        = var.location
  suffix          = var.name_suffix
  workload_code   = local.attach ? local.doc.landing_zone : null
}

# The vault's private endpoint has no DNS zone group (the zone is the hub's): its IP becomes the record this state
# writes. The workload's repository applies before the landing-zone file (guide page 06), so the endpoint exists.
data "azurerm_private_endpoint_connection" "key_vault" {
  count = local.attach ? 1 : 0

  name                = local.landing_zone_names.key_vault_private_endpoint
  resource_group_name = local.landing_zone_names.resource_group

  lifecycle {
    postcondition {
      condition     = length(self.private_service_connection) == 1 && try(self.private_service_connection[0].status, "") == "Approved" && can(cidrhost("${self.private_service_connection[0].private_ip_address}/32", 0))
      error_message = "The private endpoint ${local.landing_zone_names.key_vault_private_endpoint} of the landing zone's Key Vault must be approved and have an IP: apply the workload's repository (its landing zone) before its landing-zone file (ADR-053)."
    }
  }
}

# Read only for a valid file: a broken file reports through the contract, not as "VNet not found".
data "azurerm_virtual_network" "landing_zone" {
  count = local.attach ? 1 : 0

  name                = local.vnet.name
  resource_group_name = local.vnet.resource_group_name

  lifecycle {
    # nsg-pe admits landing zone traffic from the environment's block only (brief 5.10): outside it, peering would
    # work and every call would time out. Containment: same network address at the block's prefix length.
    postcondition {
      condition = alltrue([
        for prefix in self.address_space :
        tonumber(split("/", prefix)[1]) >= tonumber(split("/", var.allowed_app_address_space)[1]) &&
        cidrhost("${split("/", prefix)[0]}/${split("/", var.allowed_app_address_space)[1]}", 0) == cidrhost(var.allowed_app_address_space, 0)
      ])
      error_message = "The landing zone VNet (${join(", ", self.address_space)}) must lie inside ${var.allowed_app_address_space}; each landing zone takes the next free /22 (guide page 04, ADR-019)."
    }
    # Overlapping ranges cannot be peered. Aligned CIDR blocks overlap exactly when one contains the other.
    postcondition {
      condition = alltrue(flatten([
        for a in self.address_space : [
          for h in data.azurerm_virtual_network.hub.address_space : !(
            cidrhost("${split("/", a)[0]}/${min(tonumber(split("/", a)[1]), tonumber(split("/", h)[1]))}", 0) ==
            cidrhost("${split("/", h)[0]}/${min(tonumber(split("/", a)[1]), tonumber(split("/", h)[1]))}", 0)
          )
        ]
      ]))
      error_message = "The landing zone VNet (${join(", ", self.address_space)}) overlaps the hub (${join(", ", data.azurerm_virtual_network.hub.address_space)})."
    }
  }
}
