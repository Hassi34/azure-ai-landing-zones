# Resource providers are registered before anything is created in the subscription (platform ADR-0260):
# a new pay-as-you-go subscription has neither Microsoft.Network nor Microsoft.ManagedIdentity registered,
# and sub-vending would only register them after creating its resources.
resource "azapi_resource_action" "resource_provider" {
  for_each = local.resource_providers

  type        = "Microsoft.Resources/subscriptions@2021-04-01"
  resource_id = local.subscription_resource_id
  action      = "providers/${each.key}/register"
  method      = "POST"
}

# Registration is asynchronous; give it time before the first resources are created. Resource groups take
# their location from here, which orders every resource group, identity, VNet and route table after it.
resource "time_sleep" "resource_providers" {
  create_duration = "60s"

  triggers = {
    location = var.location
  }

  depends_on = [azapi_resource_action.resource_provider]
}

locals {
  location_after_registration = time_sleep.resource_providers.triggers["location"]

  resource_groups = merge(
    {
      state = {
        name     = module.naming_state.names.resource_group
        location = local.location_after_registration
        tags     = module.tags_subscription.tags
      }
    },
    # Azure creates NetworkWatcherRG with the first VNet; creating it here keeps it tagged and in code.
    length(local.spokes) == 0 ? {} : {
      network_watcher = {
        name     = "NetworkWatcherRG"
        location = local.location_after_registration
        tags     = module.tags_subscription.tags
      }
    },
    { for env in keys(local.envs) : "workload-${env}" => {
      name     = module.naming_env[env].names.resource_group
      location = local.location_after_registration
      tags     = module.tags_env[env].tags
    } },
    { for env in keys(local.spokes) : "network-${env}" => {
      name     = module.naming_network[env].names.resource_group
      location = local.location_after_registration
      tags     = module.tags_env[env].tags
    } },
  )

  # Spokes (platform ADR-0055, ADR-0067, ADR-0253): a /22 from the environment's IPAM pool (or a static
  # range), DNS through the hub resolver, peered to the hub both ways. No subnets: templates add them.
  virtual_networks = {
    for env, s in local.spokes : env => {
      name               = module.naming_env[env].names.virtual_network
      resource_group_key = "network-${env}"
      address_space      = s.address_space == null ? null : [s.address_space]
      ipam_pools = s.ip_pool == null ? null : [{
        id            = var.network.ip_pool_ids[s.ip_pool]
        prefix_length = s.prefix_length
      }]
      dns_servers = var.network.dns_servers

      hub_peering_enabled      = true
      hub_network_resource_id  = var.network.hub_virtual_network_id
      hub_peering_direction    = "both"
      hub_peering_name_tohub   = "peer-to-${local.hub_virtual_network_name}"
      hub_peering_name_fromhub = "peer-to-${module.naming_env[env].names.virtual_network}"
      # The hub has no VPN/ExpressRoute gateway (GatewaySubnet reserved only, platform ADR-0084).
      hub_peering_options_tohub = {
        allow_forwarded_traffic = true
        use_remote_gateways     = false
      }
      hub_peering_options_fromhub = {
        allow_forwarded_traffic = true
        allow_gateway_transit   = false
      }

      tags = module.tags_env[env].tags
    }
  }

  # 0.0.0.0/0 to the hub firewall (platform ADR-0037, ADR-0043); BGP propagation off so nothing bypasses it.
  route_tables = {
    for env in keys(local.spokes) : env => {
      name                          = module.naming_env[env].names.route_table
      location                      = var.location
      resource_group_key            = "network-${env}"
      bgp_route_propagation_enabled = false
      tags                          = module.tags_env[env].tags
      routes = {
        default = {
          name                   = "default-to-hub-firewall"
          address_prefix         = "0.0.0.0/0"
          next_hop_type          = "VirtualAppliance"
          next_hop_in_ip_address = var.network.firewall_private_ip
        }
      }
    }
  }
}

# Adopts the existing subscription (platform ADR-0054, ADR-0087, ADR-0250): display name, mandatory tags and
# management group, plus the resource groups, spokes, route tables, identities and role assignments.
module "subscription" {
  source  = "Azure/avm-ptn-alz-sub-vending/azure"
  version = "0.3.4"

  location         = var.location
  enable_telemetry = var.enable_telemetry

  subscription_alias_enabled                        = false
  subscription_id                                   = local.subscription_id
  subscription_update_existing                      = true
  subscription_display_name                         = local.lz.subscription.display_name
  subscription_tags                                 = module.tags_subscription.tags
  subscription_management_group_association_enabled = true
  subscription_management_group_id                  = local.lz.subscription.management_group_id
  subscription_register_resource_providers_enabled  = false

  resource_group_creation_enabled = true
  resource_groups                 = local.resource_groups

  virtual_network_enabled = length(local.spokes) > 0
  virtual_networks        = local.virtual_networks

  route_table_enabled = length(local.spokes) > 0
  route_tables        = local.route_tables

  role_assignment_enabled = length(local.group_role_assignments) > 0
  role_assignments        = local.group_role_assignments

  umi_enabled             = true
  user_managed_identities = local.user_managed_identities
}
