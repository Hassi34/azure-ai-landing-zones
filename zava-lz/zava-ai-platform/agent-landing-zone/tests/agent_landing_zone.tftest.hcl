# Plan-only tests with mocked providers: no Azure access needed. They check the template's own logic
# (names, subnet layout, toggles, guards, request bodies, role assignments). Nothing here proves that Azure
# accepts the payloads — see README "What is mock-tested only".

mock_provider "azurerm" {
  mock_data "azurerm_subscriptions" {
    defaults = {
      subscriptions = [
        {
          display_name          = "sub-aigw-dev"
          subscription_id       = "00000000-0000-0000-0000-0000000000a1"
          tenant_id             = "00000000-0000-0000-0000-00000000aaaa"
          id                    = "/subscriptions/00000000-0000-0000-0000-0000000000a1"
          location_placement_id = ""
          quota_id              = ""
          spending_limit        = ""
          state                 = "Enabled"
          tags                  = {}
        },
        {
          display_name          = "sub-platform"
          subscription_id       = "00000000-0000-0000-0000-0000000000b2"
          tenant_id             = "00000000-0000-0000-0000-00000000aaaa"
          id                    = "/subscriptions/00000000-0000-0000-0000-0000000000b2"
          location_placement_id = ""
          quota_id              = ""
          spending_limit        = ""
          state                 = "Enabled"
          tags                  = {}
        },
        {
          # same display name in another tenant: must be ignored
          display_name          = "sub-platform"
          subscription_id       = "99999999-0000-0000-0000-0000000000b2"
          tenant_id             = "99999999-0000-0000-0000-00000000bbbb"
          id                    = "/subscriptions/99999999-0000-0000-0000-0000000000b2"
          location_placement_id = ""
          quota_id              = ""
          spending_limit        = ""
          state                 = "Enabled"
          tags                  = {}
        },
      ]
    }
  }

  mock_data "azurerm_resource_group" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000ska/resourceGroups/rg-ska-dev-eus2-001"
    }
  }
}

mock_provider "azapi" {
  mock_data "azapi_client_config" {
    defaults = {
      subscription_id = "00000000-0000-0000-0000-000000000ska"
      tenant_id       = "00000000-0000-0000-0000-00000000aaaa"
    }
  }
}

mock_provider "modtm" {}
mock_provider "random" {}
mock_provider "time" {}

override_data {
  target = data.azapi_resource.virtual_network
  values = {
    location = "eastus2"
    output = {
      properties = { addressSpace = { addressPrefixes = ["10.100.64.0/22"] } }
    }
  }
}

override_data {
  target = data.azapi_resource.ai_trace_workspace
  values = {
    id = "/subscriptions/00000000-0000-0000-0000-0000000000a1/resourceGroups/rg-aigw-dev-eus2-001/providers/Microsoft.OperationalInsights/workspaces/log-aigw-trace-dev-eus2-001"
  }
}

override_data {
  target = data.azapi_resource.ampls
  values = {
    id = "/subscriptions/00000000-0000-0000-0000-0000000000b2/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Insights/privateLinkScopes/ampls-hub-eus2-001"
  }
}

variables {
  workload    = "ska"
  environment = "dev"
  tags = {
    owner               = "App-ska-Owners"
    cost_center         = "clinical-apps"
    data_classification = "PHI"
    criticality         = "Tier2"
  }
  virtual_network_id = "/subscriptions/00000000-0000-0000-0000-000000000ska/resourceGroups/rg-ska-network-dev-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-ska-dev-eus2-001"
  route_table_id     = "/subscriptions/00000000-0000-0000-0000-000000000ska/resourceGroups/rg-ska-network-dev-eus2-001/providers/Microsoft.Network/routeTables/rt-ska-dev-eus2-001"
  ai_gateway = {
    endpoint = "https://apim-aigw-dev-eus2-1a2b.azure-api.net"
    audience = "api://app-aigw-dev"
    models = [
      { name = "gpt-5-nano", model_name = "gpt-5-nano", model_version = "2025-08-07" },
    ]
  }
  ai_gateway_subscription_key = "test-key-not-a-secret"
  resource_group              = { create = true }
}

run "names_follow_the_naming_convention" {
  command = plan

  assert {
    condition     = azurerm_resource_group.this[0].name == "rg-ska-dev-eus2-001"
    error_message = "Unexpected resource group name: ${azurerm_resource_group.this[0].name}"
  }

  assert {
    condition     = can(regex("^aif-ska-dev-eus2-[0-9a-f]{4}$", azapi_resource.foundry_account.name))
    error_message = "Foundry account name must be aif-<workload>-<env>-<region>-<suffix>: ${azapi_resource.foundry_account.name}"
  }

  assert {
    condition     = azapi_resource.foundry_project["main"].name == "proj-ska-main-dev-eus2-001"
    error_message = "Unexpected project name."
  }

  assert {
    condition = alltrue([
      can(regex("^stskaagentdeveus2[0-9a-f]{4}$", output.names.agent_storage)),
      can(regex("^stskadocsdeveus2[0-9a-f]{4}$", output.names.documents_storage)),
      can(regex("^crskadeveus2[0-9a-f]{4}$", output.names.container_registry)),
      can(regex("^kv-ska-dev-eus2-[0-9a-f]{4}$", output.names.key_vault)),
      length(output.names.agent_storage) <= 24,
      length(output.names.documents_storage) <= 24,
    ])
    error_message = "Globally unique names do not follow the convention."
  }

  assert {
    condition     = azurerm_resource_group.this[0].tags["DataClassification"] == "PHI" && azurerm_resource_group.this[0].tags["ManagedBy"] == "zava-ska/infra" && azurerm_resource_group.this[0].tags["Environment"] == "dev"
    error_message = "Healthcare tags are not applied."
  }
}

run "subnets_fill_the_vended_22" {
  command = plan

  assert {
    condition     = toset(keys(output.subnets)) == toset(["agent", "pe", "acr"])
    error_message = "Default subnets are agent, private endpoints and ACR Tasks (Container Apps off)."
  }

  assert {
    condition = (
      output.subnets["agent"].address_prefix == "10.100.64.0/24" &&
      output.subnets["pe"].address_prefix == "10.100.66.0/25" &&
      output.subnets["acr"].address_prefix == "10.100.66.128/27"
    )
    error_message = "Subnet layout does not follow platform ADR-0082."
  }

  assert {
    condition     = output.subnets["agent"].delegation == "Microsoft.App/environments" && output.subnets["pe"].delegation == null
    error_message = "The agent subnet must be delegated to Microsoft.App/environments for Agent Service network injection."
  }

  assert {
    condition     = output.subnets["agent"].name == "snet-ska-dev-eus2-001-agent"
    error_message = "Unexpected subnet name."
  }
}

run "foundry_is_private_keyless_and_injected" {
  command = plan

  assert {
    condition = (
      azapi_resource.foundry_account.body.properties.publicNetworkAccess == "Disabled" &&
      azapi_resource.foundry_account.body.properties.disableLocalAuth == true &&
      azapi_resource.foundry_account.body.properties.networkAcls.defaultAction == "Deny" &&
      azapi_resource.foundry_account.body.kind == "AIServices"
    )
    error_message = "Foundry account must have public access and local auth disabled."
  }

  assert {
    condition = (
      length(azapi_resource.foundry_account.body.properties.networkInjections) == 1 &&
      azapi_resource.foundry_account.body.properties.networkInjections[0].scenario == "agent" &&
      azapi_resource.foundry_account.body.properties.networkInjections[0].useMicrosoftManagedNetwork == false
    )
    error_message = "Agent Service network injection is missing."
  }

  assert {
    condition = (
      azapi_resource.capability_host["main"].body.properties.threadStorageConnections == [output.names.cosmos] &&
      azapi_resource.capability_host["main"].body.properties.storageConnections == [output.names.agent_storage] &&
      azapi_resource.capability_host["main"].body.properties.vectorStoreConnections == [output.names.search]
    )
    error_message = "Capability host must use the BYO Cosmos DB, Storage and AI Search connections."
  }

  assert {
    condition     = alltrue([for c in [azapi_resource.connection_cosmos["main"], azapi_resource.connection_storage["main"], azapi_resource.connection_search["main"]] : c.body.properties.authType == "AAD"])
    error_message = "Agent Service connections must use Entra authentication."
  }

  assert {
    condition     = length(azurerm_private_endpoint.foundry.private_dns_zone_group) == 0 && one(azurerm_private_endpoint.foundry.private_service_connection[0].subresource_names) == "account"
    error_message = "The Foundry private endpoint must have no DNS zone group (DNS comes from platform policy)."
  }
}

run "gateway_connection_uses_project_identity_and_secret_header" {
  command = plan

  assert {
    condition = (
      azapi_resource.gateway_connection["main"].body.properties.category == "ApiManagement" &&
      azapi_resource.gateway_connection["main"].body.properties.authType == "ProjectManagedIdentity" &&
      azapi_resource.gateway_connection["main"].body.properties.audience == "api://app-aigw-dev" &&
      azapi_resource.gateway_connection["main"].body.properties.target == "https://apim-aigw-dev-eus2-1a2b.azure-api.net/openai"
    )
    error_message = "Gateway connection must be ApiManagement with the project identity and the gateway audience."
  }

  assert {
    condition = jsondecode(azapi_resource.gateway_connection["main"].body.properties.metadata.models) == [
      { name = "gpt-5-nano", properties = { model = { name = "gpt-5-nano", version = "2025-08-07", format = "OpenAI" } } }
    ]
    error_message = "Static model list is not encoded as the service expects."
  }

  assert {
    condition = jsondecode(azapi_resource.gateway_connection["main"].body.properties.metadata.secretHeaders) == {
      "api-key" = { connection = "ai-gateway-secret-headers", key = "header0" }
    }
    error_message = "secretHeaders must reference the companion connection."
  }

  assert {
    condition     = azapi_resource.gateway_key_connection["main"].body.properties.authType == "CustomKeys" && azapi_resource.gateway_key_connection["main"].body.properties.metadata.secretHeadersFor == "ai-gateway"
    error_message = "Companion key connection is wrong."
  }

  assert {
    condition     = output.ai_gateway_connection.models == ["ai-gateway/gpt-5-nano"]
    error_message = "Agents must reference models as <connection>/<model>."
  }
}

run "gateway_key_as_custom_header" {
  command = plan

  variables {
    ai_gateway = {
      endpoint     = "https://apim-aigw-dev-eus2-1a2b.azure-api.net"
      audience     = "api://app-aigw-dev"
      key_delivery = "custom_header"
      models       = [{ name = "gpt-5-nano", model_name = "gpt-5-nano", model_version = "2025-08-07" }]
    }
  }

  assert {
    condition     = length(azapi_resource.gateway_key_connection) == 0 && !contains(keys(azapi_resource.gateway_connection["main"].body.properties.metadata), "secretHeaders")
    error_message = "custom_header mode must not create the companion connection."
  }
}

run "gateway_needs_a_key" {
  command = plan

  variables {
    ai_gateway_subscription_key = null
  }

  expect_failures = [var.ai_gateway_subscription_key]
}

run "no_gateway_connection_when_not_configured" {
  command = plan

  variables {
    ai_gateway                  = null
    ai_gateway_subscription_key = null
  }

  assert {
    condition     = length(azapi_resource.gateway_connection) == 0 && output.ai_gateway_connection == null
    error_message = "No gateway connection expected."
  }
}

run "observability_binds_to_the_trace_workspace_and_ampls" {
  command = plan

  assert {
    condition     = output.application_insights.ai_trace_workspace_id == "/subscriptions/00000000-0000-0000-0000-0000000000a1/resourceGroups/rg-aigw-dev-eus2-001/providers/Microsoft.OperationalInsights/workspaces/log-aigw-trace-dev-eus2-001"
    error_message = "Application Insights must bind to the environment's AI trace workspace."
  }

  assert {
    condition     = data.azapi_resource.ai_trace_workspace[0].parent_id == "/subscriptions/00000000-0000-0000-0000-0000000000a1/resourceGroups/rg-aigw-dev-eus2-001"
    error_message = "Trace workspace lookup must resolve sub-aigw-dev by display name in this tenant."
  }

  assert {
    condition     = data.azapi_resource.ampls[0].parent_id == "/subscriptions/00000000-0000-0000-0000-0000000000b2/resourceGroups/rg-hub-eus2-001" && data.azapi_resource.ampls[0].name == "ampls-hub-eus2-001"
    error_message = "AMPLS lookup must resolve sub-platform in this tenant only."
  }
}

run "explicit_ids_skip_lookups" {
  command = plan

  variables {
    ai_trace_workspace = {
      resource_id = "/subscriptions/00000000-0000-0000-0000-0000000000a1/resourceGroups/rg-x/providers/Microsoft.OperationalInsights/workspaces/log-x"
    }
    azure_monitor_private_link_scope = { enabled = false }
  }

  assert {
    condition     = length(data.azapi_resource.ai_trace_workspace) == 0 && length(data.azapi_resource.ampls) == 0 && length(data.azurerm_subscriptions.by_name) == 0
    error_message = "Explicit IDs must not trigger lookups."
  }

  assert {
    condition     = output.application_insights.ampls_id == null
    error_message = "AMPLS disabled must not be linked."
  }
}

run "role_assignments_for_agent_service" {
  command = plan

  override_module {
    target          = module.cosmos
    override_during = plan
    outputs = {
      resource_id = "/subscriptions/00000000-0000-0000-0000-000000000ska/resourceGroups/rg-ska-dev-eus2-001/providers/Microsoft.DocumentDB/databaseAccounts/cosmos-ska-dev-eus2-1a2b"
    }
  }

  assert {
    condition = toset([for k, v in azurerm_role_assignment.this : v.role_definition_name if startswith(k, "project-main-")]) == toset([
      "Cosmos DB Operator", "Storage Blob Data Contributor", "Search Index Data Contributor", "Search Service Contributor",
      "Storage Blob Data Reader", "AcrPull", "App Configuration Data Reader", "Key Vault Secrets User", "Monitoring Metrics Publisher",
    ])
    error_message = "Unexpected project role set."
  }

  assert {
    condition     = azurerm_role_assignment.agent_storage_containers["main"].role_definition_name == "Storage Blob Data Owner" && azurerm_role_assignment.agent_storage_containers["main"].condition_version == "2.0"
    error_message = "Agent container access must be conditional Blob Data Owner."
  }

  assert {
    condition = (
      azapi_resource.cosmos_enterprise_memory["main"].body.properties.roleDefinitionId == "/subscriptions/00000000-0000-0000-0000-000000000ska/resourceGroups/rg-ska-dev-eus2-001/providers/Microsoft.DocumentDB/databaseAccounts/cosmos-ska-dev-eus2-1a2b/sqlRoleDefinitions/00000000-0000-0000-0000-000000000002" &&
      azapi_resource.cosmos_enterprise_memory["main"].body.properties.scope == "/subscriptions/00000000-0000-0000-0000-000000000ska/resourceGroups/rg-ska-dev-eus2-001/providers/Microsoft.DocumentDB/databaseAccounts/cosmos-ska-dev-eus2-1a2b/dbs/enterprise_memory"
    )
    error_message = "Cosmos DB Built-in Data Contributor expected on enterprise_memory."
  }

  assert {
    condition     = length([for k, v in azurerm_role_assignment.this : k if startswith(k, "workload-")]) == 0
    error_message = "No workload identity grants while Container Apps is off."
  }
}

run "two_projects" {
  command = plan

  variables {
    foundry_projects = { main = {}, triage = { display_name = "Triage" } }
  }

  assert {
    condition     = length(azapi_resource.capability_host) == 2 && length(azapi_resource.gateway_connection) == 2 && length([for k, v in azurerm_role_assignment.this : k if startswith(k, "project-")]) == 18
    error_message = "Every project needs its own capability host, gateway connection and grants."
  }
}

run "container_apps_and_durable_task_pair" {
  command = plan

  variables {
    enable_container_apps         = true
    enable_durable_task_scheduler = true
  }

  assert {
    condition     = output.subnets["aca"].address_prefix == "10.100.65.0/24" && output.subnets["aca"].delegation == "Microsoft.App/environments"
    error_message = "Container Apps subnet must be the second /24, delegated."
  }

  assert {
    condition     = toset(keys(azurerm_private_endpoint.optional)) == toset(["cae", "dts"]) && alltrue([for pe in azurerm_private_endpoint.optional : length(pe.private_dns_zone_group) == 0])
    error_message = "Container Apps and Durable Task Scheduler need private endpoints without DNS zone groups."
  }

  assert {
    condition     = azapi_resource.durable_task_scheduler[0].body.properties.sku.name == "Consumption" && azapi_resource.durable_task_scheduler[0].body.properties.publicNetworkAccess == "Disabled"
    error_message = "Durable Task Scheduler must be Consumption and private."
  }

  assert {
    condition     = azurerm_role_assignment.this["workload-durable_task"].role_definition_name == "Durable Task Data Contributor"
    error_message = "The workload identity needs Durable Task Data Contributor."
  }
}

run "durable_task_needs_container_apps" {
  command = plan

  variables {
    enable_durable_task_scheduler = true
  }

  expect_failures = [var.enable_durable_task_scheduler]
}

run "bing_refused_for_phi" {
  command = plan

  variables {
    enable_grounding_with_bing = true
  }

  expect_failures = [var.enable_grounding_with_bing]
}

run "bing_allowed_for_non_phi" {
  command = plan

  variables {
    tags = {
      owner               = "App-hr-Owners"
      cost_center         = "clinical-apps"
      data_classification = "Internal"
      criticality         = "Tier3"
    }
    enable_grounding_with_bing = true
  }

  assert {
    condition     = azapi_resource.bing[0].body.kind == "Bing.Grounding" && azapi_resource.bing_connection[0].body.properties.category == "GroundingWithBingSearch"
    error_message = "Grounding with Bing resource and connection expected."
  }
}

run "postgresql_needs_an_entra_admin" {
  command = plan

  variables {
    enable_postgresql = true
  }

  expect_failures = [var.enable_postgresql]
}

run "postgresql_entra_only" {
  command = plan

  variables {
    enable_postgresql = true
    postgresql = {
      entra_administrator = { object_id = "44444444-4444-4444-4444-444444444444", principal_name = "App-ska-Owners" }
    }
  }

  assert {
    condition     = length(module.postgresql) == 1
    error_message = "PostgreSQL expected."
  }
}

run "acr_tasks_pool_starts_at_zero" {
  command = plan

  assert {
    condition     = azapi_resource.acr_agent_pool[0].body.properties.count == 0 && azapi_resource.acr_agent_pool[0].body.properties.tier == "S1"
    error_message = "ACR Tasks pool must start at zero instances."
  }
}

run "acr_tasks_pool_can_be_dropped" {
  command = plan

  variables {
    acr_tasks_agent_pool = { enabled = false }
  }

  assert {
    condition     = length(azapi_resource.acr_agent_pool) == 0 && !contains(keys(output.subnets), "acr")
    error_message = "Disabled pool must remove its subnet as well."
  }
}

run "existing_resource_group" {
  command = plan

  variables {
    resource_group = { create = false }
  }

  assert {
    condition     = length(azurerm_resource_group.this) == 0 && output.resource_group_id == "/subscriptions/00000000-0000-0000-0000-000000000ska/resourceGroups/rg-ska-dev-eus2-001"
    error_message = "An existing resource group must be read, not created."
  }
}

run "non_22_spoke_needs_explicit_prefixes" {
  command = plan

  override_data {
    target = data.azapi_resource.virtual_network
    values = {
      location = "eastus2"
      output   = { properties = { addressSpace = { addressPrefixes = ["10.100.64.0/21"] } } }
    }
  }

  expect_failures = [data.azapi_resource.virtual_network]
}

run "non_22_spoke_with_explicit_prefixes" {
  command = plan

  override_data {
    target = data.azapi_resource.virtual_network
    values = {
      location = "eastus2"
      output   = { properties = { addressSpace = { addressPrefixes = ["10.100.64.0/21"] } } }
    }
  }

  variables {
    subnet_address_prefixes = {
      agent             = "10.100.64.0/24"
      private_endpoints = "10.100.65.0/24"
      container_apps    = "10.100.66.0/24"
      acr_tasks         = "10.100.67.0/27"
    }
  }

  assert {
    condition     = output.subnets["pe"].address_prefix == "10.100.65.0/24"
    error_message = "Explicit prefixes must be used."
  }
}

run "vnet_in_another_region_is_rejected" {
  command = plan

  override_data {
    target = data.azapi_resource.virtual_network
    values = {
      location = "centralus"
      output   = { properties = { addressSpace = { addressPrefixes = ["10.101.64.0/22"] } } }
    }
  }

  expect_failures = [data.azapi_resource.virtual_network]
}

run "foundry_purged_on_destroy_by_default" {
  command = plan

  assert {
    condition = (
      length(azapi_resource_action.foundry_purge_on_destroy) == 1 &&
      azapi_resource_action.foundry_purge_on_destroy[0].when == "destroy" &&
      azapi_resource_action.foundry_purge_on_destroy[0].method == "DELETE" &&
      startswith(azapi_resource_action.foundry_purge_on_destroy[0].type, "Microsoft.CognitiveServices/locations/resourceGroups/deletedAccounts@")
    )
    error_message = "The soft-deleted Foundry account is purged after destroy so a rebuild can reuse the name (platform ADR-0122)."
  }
}

run "foundry_purge_can_be_switched_off" {
  command = plan

  variables {
    purge_soft_deleted_on_destroy = false
  }

  assert {
    condition     = length(azapi_resource_action.foundry_purge_on_destroy) == 0
    error_message = "Production keeps the soft-delete recovery window."
  }
}
