# Private endpoints for the resources that have no Azure Verified Module with an endpoint interface
# (Foundry account, Durable Task Scheduler, Container Apps environment). All private endpoints of the
# template — these and the ones inside the AVM modules — have no DNS zone group: the platform's
# DeployIfNotExists policies add it (platform ADR-0039, ADR-0073; ai-platform ADR-0155), so Terraform
# ignores the zone group the policy writes.

locals {
  private_endpoint_subnet_id = local.subnet_ids["pe"]

  # Shared settings for the AVM modules' `private_endpoints` input.
  avm_private_endpoint = {
    subnet_resource_id            = local.subnet_ids["pe"]
    private_dns_zone_resource_ids = []
    tags                          = local.tags
  }
}

resource "azurerm_private_endpoint" "foundry" {
  name                          = "pep-${local.names.foundry_account}-account"
  location                      = var.location
  resource_group_name           = local.resource_group_name
  subnet_id                     = local.private_endpoint_subnet_id
  custom_network_interface_name = "nic-pep-${local.names.foundry_account}-account"
  tags                          = local.tags

  private_service_connection {
    name                           = "psc-${local.names.foundry_account}-account"
    private_connection_resource_id = azapi_resource.foundry_account.id
    subresource_names              = ["account"]
    is_manual_connection           = false
  }

  lifecycle {
    ignore_changes = [private_dns_zone_group]
  }
}

locals {
  optional_private_endpoints = merge(
    var.enable_durable_task_scheduler ? {
      dts = {
        name        = local.names.durable_task_scheduler
        resource_id = azapi_resource.durable_task_scheduler[0].id
        subresource = "scheduler"
      }
    } : {},
    var.enable_container_apps ? {
      cae = {
        name        = local.names.container_apps_environment
        resource_id = azapi_resource.container_apps_environment[0].id
        subresource = "managedEnvironments"
      }
    } : {},
  )
}

resource "azurerm_private_endpoint" "optional" {
  for_each = local.optional_private_endpoints

  name                          = "pep-${each.value.name}-${each.value.subresource}"
  location                      = var.location
  resource_group_name           = local.resource_group_name
  subnet_id                     = local.private_endpoint_subnet_id
  custom_network_interface_name = "nic-pep-${each.value.name}-${each.value.subresource}"
  tags                          = local.tags

  private_service_connection {
    name                           = "psc-${each.value.name}-${each.value.subresource}"
    private_connection_resource_id = each.value.resource_id
    subresource_names              = [each.value.subresource]
    is_manual_connection           = false
  }

  lifecycle {
    ignore_changes = [private_dns_zone_group]
  }
}
