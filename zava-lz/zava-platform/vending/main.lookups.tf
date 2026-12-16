# Platform values found by deterministic names (platform ADR-0080, ADR-0253). Read at plan time by the
# plan identity (Reader at the Tenant Root Group); the apply identity applies the saved plan.

# Hub subscription by display name — no subscription IDs are committed for platform subscriptions.
data "azapi_resource_list" "subscriptions" {
  type                   = "Microsoft.Resources/subscriptions@2022-12-01"
  parent_id              = "/"
  response_export_values = ["*"]
}

locals {
  hub_subscription_ids = [
    for s in try(data.azapi_resource_list.subscriptions.output.value, []) : s.subscriptionId if try(s.displayName, "") == var.hub.subscription_name
  ]
  hub_subscription_id = try(local.hub_subscription_ids[0], "unknown")

  hub_virtual_network_id = "/subscriptions/${local.hub_subscription_id}/resourceGroups/${var.hub.resource_group_name}/providers/Microsoft.Network/virtualNetworks/${var.hub.virtual_network_name}"
  network_manager_id     = "/subscriptions/${local.hub_subscription_id}/resourceGroups/${var.ip_pools.resource_group_name}/providers/Microsoft.Network/networkManagers/${var.ip_pools.network_manager_name}"
}

data "azapi_resource" "hub_virtual_network" {
  type                   = "Microsoft.Network/virtualNetworks@2024-07-01"
  resource_id            = local.hub_virtual_network_id
  response_export_values = ["properties.subnets"]

  lifecycle {
    precondition {
      condition     = length(local.hub_subscription_ids) == 1
      error_message = "Expected exactly one subscription named ${var.hub.subscription_name}, found ${length(local.hub_subscription_ids)}."
    }

    postcondition {
      condition = (
        (var.hub.firewall_private_ip != null || contains([for s in self.output.properties.subnets : s.name], var.hub.firewall_subnet_name)) &&
        (var.hub.dns_servers != null || contains([for s in self.output.properties.subnets : s.name], var.hub.dns_resolver_inbound_subnet_name))
      )
      error_message = "The hub VNet has no ${var.hub.firewall_subnet_name} or ${var.hub.dns_resolver_inbound_subnet_name} subnet; set hub.firewall_private_ip / hub.dns_servers or fix the names."
    }
  }
}

locals {
  hub_subnet_prefixes = {
    for s in data.azapi_resource.hub_virtual_network.output.properties.subnets :
    s.name => try(s.properties.addressPrefix, s.properties.addressPrefixes[0])
  }

  # Azure hands out the 4th address of a subnet first: the firewall's private IP, and the resolver inbound
  # endpoint's static address in platform/.
  firewall_private_ip = (
    var.hub.firewall_private_ip != null
    ? var.hub.firewall_private_ip
    : cidrhost(lookup(local.hub_subnet_prefixes, var.hub.firewall_subnet_name, "0.0.0.0/32"), 4)
  )
  dns_servers = (
    var.hub.dns_servers != null
    ? var.hub.dns_servers
    : [cidrhost(lookup(local.hub_subnet_prefixes, var.hub.dns_resolver_inbound_subnet_name, "0.0.0.0/32"), 4)]
  )
}

# Only the pools the definitions use; a missing pool fails the plan.
data "azapi_resource" "ip_pool" {
  for_each = local.used_ip_pools

  type        = "Microsoft.Network/networkManagers/ipamPools@2024-07-01"
  resource_id = "${local.network_manager_id}/ipamPools/${lookup(var.ip_pools.pools, each.key, "undefined-pool")}"

  lifecycle {
    precondition {
      condition     = contains(keys(var.ip_pools.pools), each.key)
      error_message = "IP pool key '${each.key}' is not defined in ip_pools.pools (${join(", ", keys(var.ip_pools.pools))})."
    }
  }
}

# Persona groups created by identity/ (platform ADR-0105); needs Group.Read.All for the plan identity
# (platform ADR-0261).
data "azuread_group" "this" {
  for_each = local.group_names

  display_name     = each.key
  security_enabled = true
}

data "azuredevops_project" "this" {
  name = var.azure_devops.project_name
}

data "azuredevops_identity_user" "approver" {
  for_each = toset(var.azure_devops.approvers)

  name          = each.key
  search_filter = "MailAddress"
}
