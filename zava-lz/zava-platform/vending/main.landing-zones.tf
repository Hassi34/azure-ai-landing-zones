# One module instance per definition file (platform ADR-0250, ADR-0251).
module "landing_zone" {
  source   = "./modules/landing-zone"
  for_each = local.definitions

  landing_zone = each.value
  tenant_id    = var.tenant_id
  location     = var.location

  network = {
    hub_virtual_network_id = local.hub_virtual_network_id
    firewall_private_ip    = local.firewall_private_ip
    dns_servers            = local.dns_servers
    ip_pool_ids            = { for key, pool in data.azapi_resource.ip_pool : key => pool.resource_id }
  }

  group_object_ids = { for name, g in data.azuread_group.this : name => g.object_id }

  azure_devops = {
    project_id   = data.azuredevops_project.this.id
    approver_ids = [for u in data.azuredevops_identity_user.approver : u.id]
  }

  plan_reader_role_guid = local.plan_reader_role_guid

  cost_alert_emails  = var.cost_alert_emails
  resource_providers = var.resource_providers
  enable_telemetry   = var.enable_telemetry
}
