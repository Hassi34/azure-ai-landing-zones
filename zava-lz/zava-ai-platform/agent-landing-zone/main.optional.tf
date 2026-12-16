# Optional components, off by default (platform ADR-0059; ai-platform ADR-0019, ADR-0024, ADR-0034, ADR-0157).

# --- Container Apps environment (+ the workload identity its apps and workers use) -------------------------

module "workload_identity" {
  source  = "Azure/avm-res-managedidentity-userassignedidentity/azurerm"
  version = "0.6.0"
  count   = var.enable_container_apps ? 1 : 0

  name                = local.names.workload_identity
  location            = var.location
  resource_group_name = local.resource_group_name

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}

# Raw AzAPI instead of the AVM module: AVM 0.6.0 reads workspace keys through an ephemeral resource, which
# Terraform's mock providers cannot test, and this environment sends no logs to a workspace anyway.
resource "azapi_resource" "container_apps_environment" {
  count = var.enable_container_apps ? 1 : 0

  type      = "Microsoft.App/managedEnvironments@2026-01-01"
  name      = local.names.container_apps_environment
  parent_id = local.resource_group_id
  location  = var.location
  tags      = local.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [module.workload_identity[0].resource_id]
  }

  body = {
    properties = {
      # Workload profiles environment with only the Consumption profile: no idle cost.
      workloadProfiles = [{ name = "Consumption", workloadProfileType = "Consumption" }]
      # VNet-integrated (egress through the hub firewall); inbound only through the private endpoint, whose
      # DNS record comes from the platform policy (platform ADR-0073).
      vnetConfiguration = {
        infrastructureSubnetId = local.subnet_ids["aca"]
        internal               = false
      }
      publicNetworkAccess = "Disabled"
      zoneRedundant       = false
      # Logs flow through diagnostic settings created by policy (platform ADR-0047).
      appLogsConfiguration = { destination = "azure-monitor" }
    }
  }

  response_export_values = ["properties.defaultDomain", "properties.staticIp"]
}

# --- Durable Task Scheduler (pair with Container Apps, ai-platform ADR-0034) --------------------------------

resource "azapi_resource" "durable_task_scheduler" {
  count = var.enable_durable_task_scheduler ? 1 : 0

  type      = "Microsoft.DurableTask/schedulers@2026-02-01"
  name      = local.names.durable_task_scheduler
  parent_id = local.resource_group_id
  location  = var.location
  tags      = local.tags

  body = {
    properties = {
      sku = merge(
        { name = var.durable_task_scheduler.sku },
        var.durable_task_scheduler.capacity == null ? {} : { capacity = var.durable_task_scheduler.capacity },
      )
      ipAllowlist         = []
      publicNetworkAccess = "Disabled"
    }
  }

  response_export_values = ["properties.endpoint"]
}

resource "azapi_resource" "durable_task_hub" {
  for_each = var.enable_durable_task_scheduler ? toset(var.durable_task_scheduler.task_hub_names) : toset([])

  type      = "Microsoft.DurableTask/schedulers/taskHubs@2026-02-01"
  name      = each.key
  parent_id = azapi_resource.durable_task_scheduler[0].id
  body      = { properties = {} }
}

# --- PostgreSQL Flexible Server (Entra authentication only) -----------------------------------------------

module "postgresql" {
  source  = "Azure/avm-res-dbforpostgresql-flexibleserver/azurerm"
  version = "0.2.3"
  count   = var.enable_postgresql ? 1 : 0

  name                = local.names.postgresql
  location            = var.location
  resource_group_name = local.resource_group_name

  server_version                = var.postgresql.server_version
  sku_name                      = var.postgresql.sku_name
  storage_mb                    = var.postgresql.storage_mb
  backup_retention_days         = var.postgresql.backup_retention_days
  geo_redundant_backup_enabled  = false
  high_availability             = null
  zone                          = null
  public_network_access_enabled = false

  authentication = {
    active_directory_auth_enabled = true
    password_auth_enabled         = false
    tenant_id                     = local.tenant_id
  }
  ad_administrator = {
    admin = {
      tenant_id      = local.tenant_id
      object_id      = var.postgresql.entra_administrator.object_id
      principal_name = var.postgresql.entra_administrator.principal_name
      principal_type = var.postgresql.entra_administrator.principal_type
    }
  }

  private_endpoints = {
    postgresqlServer = merge(local.avm_private_endpoint, {
      name                            = "pep-${local.names.postgresql}-postgresqlServer"
      network_interface_name          = "nic-pep-${local.names.postgresql}-postgresqlServer"
      private_service_connection_name = "psc-${local.names.postgresql}-postgresqlServer"
    })
  }
  private_endpoints_manage_dns_zone_group = false

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}

# --- Grounding with Bing (non-PHI landing zones only, ai-platform ADR-0024) ---------------------------------

resource "azapi_resource" "bing" {
  count = var.enable_grounding_with_bing ? 1 : 0

  type      = "Microsoft.Bing/accounts@2025-05-01-preview"
  name      = local.names.bing
  parent_id = local.resource_group_id
  location  = "global"
  tags      = local.tags

  body = {
    kind = "Bing.Grounding"
    sku  = { name = "G1" }
  }

  # azapi 2.13.0 has no schema for Microsoft.Bing/accounts.
  schema_validation_enabled = false
  response_export_values    = ["properties.endpoint"]
}

# The Bing resource only supports keys. A data source (not an ephemeral resource, which mock providers can't
# test) reads the key, so it is in state as a sensitive value — acceptable for a non-PHI landing zone only.
data "azapi_resource_action" "bing_keys" {
  count = var.enable_grounding_with_bing ? 1 : 0

  type                   = "Microsoft.Bing/accounts@2025-05-01-preview"
  resource_id            = azapi_resource.bing[0].id
  action                 = "listKeys"
  response_export_values = ["key1"]
}

resource "azapi_resource" "bing_connection" {
  count = var.enable_grounding_with_bing ? 1 : 0

  type      = "Microsoft.CognitiveServices/accounts/connections@${local.foundry_api}"
  name      = local.names.bing
  parent_id = azapi_resource.foundry_account.id
  locks     = local.foundry_lock
  retry     = local.foundry_retry

  body = {
    properties = {
      category      = "GroundingWithBingSearch"
      target        = azapi_resource.bing[0].output.properties.endpoint
      authType      = "ApiKey"
      isSharedToAll = true
      metadata = {
        ApiType    = "Azure"
        Location   = "global"
        ResourceId = azapi_resource.bing[0].id
      }
    }
  }

  sensitive_body = {
    properties = {
      credentials = { key = data.azapi_resource_action.bing_keys[0].output.key1 }
    }
  }
  sensitive_body_version = {
    "properties.credentials.key" = "1"
  }

  response_export_values = []
}
