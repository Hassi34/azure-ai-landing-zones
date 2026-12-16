output "landing_zones" {
  description = "Per landing zone: subscription, resource groups, spokes, state backends, identities and Azure DevOps objects."
  value = {
    for name, lz in module.landing_zone : name => {
      subscription    = lz.subscription
      resource_groups = lz.resource_groups
      spokes          = lz.spokes
      state_backends  = lz.state_backends
      identities      = lz.identities
      azure_devops    = lz.azure_devops
    }
  }
}

output "platform_network" {
  description = "Platform values resolved from deterministic names."
  value = {
    hub_subscription_id    = local.hub_subscription_id
    hub_virtual_network_id = local.hub_virtual_network_id
    firewall_private_ip    = local.firewall_private_ip
    dns_servers            = local.dns_servers
    ip_pool_ids            = { for key, pool in data.azapi_resource.ip_pool : key => pool.resource_id }
  }
}
