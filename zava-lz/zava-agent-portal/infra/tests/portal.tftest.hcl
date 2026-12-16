# Mocked providers: no Azure or Entra access. `apply` runs against the mocks only, so computed values are
# known; values the root reads from Azure are set with mock_data / override_data.

mock_provider "azurerm" {
  mock_data "azurerm_client_config" {
    defaults = {
      tenant_id       = "00000000-0000-0000-0000-00000000aaaa"
      subscription_id = "00000000-0000-0000-0000-0000000000c3" # sub-portal
      object_id       = "00000000-0000-0000-0000-0000000000ad" # the apply identity
      client_id       = "00000000-0000-0000-0000-0000000000ae"
    }
  }

  mock_data "azurerm_resource_group" {
    defaults = {
      id       = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-dev-eus2-001"
      name     = "rg-portal-dev-eus2-001"
      location = "eastus2"
    }
  }

  mock_data "azurerm_virtual_network" {
    defaults = {
      id            = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-network-dev-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-portal-dev-eus2-001"
      address_space = ["10.100.64.0/22"]
    }
  }

  mock_data "azurerm_route_table" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-network-dev-eus2-001/providers/Microsoft.Network/routeTables/rt-portal-dev-eus2-001"
    }
  }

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
          display_name          = "sub-aigw-prod"
          subscription_id       = "00000000-0000-0000-0000-0000000000a2"
          tenant_id             = "00000000-0000-0000-0000-00000000aaaa"
          id                    = "/subscriptions/00000000-0000-0000-0000-0000000000a2"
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
          # Same name in another tenant (the owner's other directory): must be ignored.
          display_name          = "sub-aigw-dev"
          subscription_id       = "99999999-0000-0000-0000-0000000000a1"
          tenant_id             = "99999999-0000-0000-0000-00000000bbbb"
          id                    = "/subscriptions/99999999-0000-0000-0000-0000000000a1"
          location_placement_id = ""
          quota_id              = ""
          spending_limit        = ""
          state                 = "Enabled"
          tags                  = {}
        },
      ]
    }
  }

  mock_resource "azurerm_user_assigned_identity" {
    defaults = {
      id           = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-dev-eus2-001/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-portal-backend-dev-eus2-001"
      principal_id = "00000000-0000-0000-0000-0000000000be"
      client_id    = "00000000-0000-0000-0000-0000000000bf"
    }
  }

  mock_resource "azurerm_cosmosdb_account" {
    defaults = {
      id       = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-dev-eus2-001/providers/Microsoft.DocumentDB/databaseAccounts/cosmos-portal-dev-eus2-mock"
      endpoint = "https://cosmos-portal-dev-eus2-mock.documents.azure.com:443/"
    }
  }

  mock_resource "azurerm_container_registry" {
    defaults = {
      id           = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-dev-eus2-001/providers/Microsoft.ContainerRegistry/registries/crportaldeveus2mock"
      login_server = "crportaldeveus2mock.azurecr.io"
    }
  }

  mock_resource "azurerm_application_insights" {
    defaults = {
      id                = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-dev-eus2-001/providers/Microsoft.Insights/components/appi-portal-dev-eus2-001"
      connection_string = "InstrumentationKey=00000000-0000-0000-0000-000000000000"
    }
  }

  mock_resource "azurerm_container_app_environment" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-dev-eus2-001/providers/Microsoft.App/managedEnvironments/cae-portal-dev-eus2-001"
    }
  }

  mock_resource "azurerm_container_app" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-dev-eus2-001/providers/Microsoft.App/containerApps/ca-portal-api-dev-eus2-001"
    }
  }

  mock_resource "azurerm_static_web_app" {
    defaults = {
      id                = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-dev-eus2-001/providers/Microsoft.Web/staticSites/stapp-portal-dev-eus2-001"
      default_host_name = "calm-sea-0a1b2c3d4.6.azurestaticapps.net"
    }
  }
}

mock_provider "azapi" {
  # Child resources (subnets, NSGs) are created under parent IDs, so mocked IDs must look like resource IDs.
  mock_resource "azapi_resource" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-network-dev-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-portal-dev-eus2-001/subnets/snet-mock"
    }
  }
}

mock_provider "azuread" {}
mock_provider "modtm" {}
mock_provider "random" {}
mock_provider "time" {}

override_data {
  target = data.azapi_resource.apim
  values = {
    id     = "/subscriptions/00000000-0000-0000-0000-0000000000a1/resourceGroups/rg-aigw-dev-eus2-001/providers/Microsoft.ApiManagement/service/apim-aigw-dev-eus2-mock"
    output = { properties = { gatewayUrl = "https://apim-aigw-dev-eus2-mock.azure-api.net" } }
  }
}

override_data {
  target = data.azapi_resource.api_center
  values = {
    id = "/subscriptions/00000000-0000-0000-0000-0000000000a1/resourceGroups/rg-aigw-dev-eus2-001/providers/Microsoft.ApiCenter/services/apic-aigw-dev-eus2-mock"
  }
}

override_data {
  target = data.azapi_resource.gateway_key_vault
  values = {
    id     = "/subscriptions/00000000-0000-0000-0000-0000000000a1/resourceGroups/rg-aigw-dev-eus2-001/providers/Microsoft.KeyVault/vaults/kv-aigw-dev-eus2-mock"
    output = { properties = { vaultUri = "https://kv-aigw-dev-eus2-mock.vault.azure.net/" } }
  }
}

override_data {
  target = data.azapi_resource.trace_workspace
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

override_data {
  target = data.azuread_application.portal
  values = { client_id = "00000000-0000-0000-0000-0000000000f1" }
}

override_data {
  target = data.azuread_application.gateway
  values = { client_id = "00000000-0000-0000-0000-0000000000f2" }
}

variables {
  environment = "dev"
}

run "lookups_use_deterministic_names" {
  command = plan

  assert {
    condition     = data.azurerm_resource_group.workload.name == "rg-portal-dev-eus2-001"
    error_message = "Workload resource group must be vending's rg-portal-<env>-eus2-001."
  }

  assert {
    condition     = data.azurerm_virtual_network.spoke.name == "vnet-portal-dev-eus2-001" && data.azurerm_virtual_network.spoke.resource_group_name == "rg-portal-network-dev-eus2-001"
    error_message = "Spoke lookup must use the vended names."
  }

  assert {
    condition     = data.azurerm_route_table.spoke.name == "rt-portal-dev-eus2-001"
    error_message = "Route table lookup must use the vended name."
  }

  assert {
    condition     = local.gateway_subscription_id == "00000000-0000-0000-0000-0000000000a1" && local.platform_subscription_id == "00000000-0000-0000-0000-0000000000b2"
    error_message = "Subscriptions must be found by display name in this tenant only."
  }

  assert {
    condition     = data.azapi_resource.apim.name == "apim-aigw-dev-eus2-${substr(sha256("00000000-0000-0000-0000-0000000000a1|aigw|dev|eastus2"), 0, 4)}"
    error_message = "APIM name must carry the gateway's suffix (seeded with sub-aigw-dev)."
  }

  assert {
    condition     = data.azapi_resource.api_center.name == "apic-aigw-dev-eus2-${substr(sha256("00000000-0000-0000-0000-0000000000a1|aigw|dev|eastus2"), 0, 4)}" && data.azapi_resource.api_center.parent_id == "/subscriptions/00000000-0000-0000-0000-0000000000a1/resourceGroups/rg-aigw-dev-eus2-001"
    error_message = "API Center must be looked up in the gateway's resource group."
  }

  assert {
    condition     = data.azapi_resource.gateway_key_vault.name == "kv-aigw-dev-eus2-${substr(sha256("00000000-0000-0000-0000-0000000000a1|aigw|dev|eastus2"), 0, 4)}"
    error_message = "Gateway Key Vault name must follow the shared naming module."
  }

  assert {
    condition     = data.azapi_resource.trace_workspace.name == "log-aigw-trace-dev-eus2-001" && data.azapi_resource.ampls[0].name == "ampls-hub-eus2-001"
    error_message = "Trace workspace and AMPLS names."
  }

  assert {
    condition     = data.azuread_application.portal[0].display_name == "app-portal-dev" && data.azuread_application.gateway[0].display_name == "app-aigw-dev"
    error_message = "App registrations must be found by their identity-layer names."
  }
}

run "dev_environment" {
  command = apply

  # Names (platform ADR-0020; CAF abbreviations).
  assert {
    condition = alltrue([
      azurerm_static_web_app.this.name == "stapp-portal-dev-eus2-001",
      azurerm_container_app_environment.this.name == "cae-portal-dev-eus2-001",
      azurerm_container_app.backend.name == "ca-portal-api-dev-eus2-001",
      azurerm_user_assigned_identity.backend.name == "id-portal-backend-dev-eus2-001",
      azurerm_application_insights.this.name == "appi-portal-dev-eus2-001",
      can(regex("^cosmos-portal-dev-eus2-[0-9a-f]{4}$", azurerm_cosmosdb_account.this.name)),
      can(regex("^crportaldeveus2[0-9a-f]{4}$", azurerm_container_registry.this.name)),
      module.cosmos_private_endpoint.name == "pep-portal-dev-eus2-001-cosmos",
    ])
    error_message = "Unexpected resource names."
  }

  assert {
    condition     = length(azurerm_container_app.backend.name) <= 32
    error_message = "Container app names are limited to 32 characters."
  }

  # Tags (platform ADR-0021).
  assert {
    condition = (
      azurerm_container_app.backend.tags["Environment"] == "dev" &&
      azurerm_container_app.backend.tags["DataClassification"] == "PHI" &&
      azurerm_container_app.backend.tags["ManagedBy"] == "zava-agent-portal/infra" &&
      azurerm_cosmosdb_account.this.tags["Owner"] == "AI-Platform-Ops" &&
      azurerm_static_web_app.this.tags["CostCenter"] == "ai-platform"
    )
    error_message = "Healthcare tags must be applied."
  }

  # Network (platform ADR-0082; portal ADR-0117).
  assert {
    condition     = module.subnet_container_apps.address_prefix == "10.100.64.0/24" && module.subnet_private_endpoints.address_prefix == "10.100.65.0/26"
    error_message = "Subnets must be the first /24 and the following /26 of the vended /22."
  }

  assert {
    condition     = module.subnet_container_apps.subnet_name == "snet-portal-dev-eus2-001-aca" && module.subnet_private_endpoints.subnet_name == "snet-portal-dev-eus2-001-pe"
    error_message = "Subnet names."
  }

  assert {
    condition     = module.subnet_container_apps.route_table_id == data.azurerm_route_table.spoke.id && module.subnet_private_endpoints.route_table_id == data.azurerm_route_table.spoke.id
    error_message = "Both subnets must use the vended route table (egress through the hub firewall)."
  }

  # Container Apps (portal ADR-0101, ADR-0108).
  assert {
    condition = (
      azurerm_container_app_environment.this.infrastructure_subnet_id == module.subnet_container_apps.subnet_id &&
      azurerm_container_app_environment.this.internal_load_balancer_enabled == false &&
      one(azurerm_container_app_environment.this.workload_profile).workload_profile_type == "Consumption"
    )
    error_message = "Environment must be VNet-integrated, external, Consumption workload profile only."
  }

  assert {
    condition = (
      azurerm_container_app.backend.ingress[0].external_enabled == true &&
      azurerm_container_app.backend.ingress[0].target_port == 8000 &&
      azurerm_container_app.backend.ingress[0].allow_insecure_connections == false &&
      length(azurerm_container_app.backend.ingress[0].cors) == 0
    )
    error_message = "Backend ingress: external HTTPS on 8000, no CORS (the SPA calls it same-origin through the Static Web App)."
  }

  assert {
    condition = (
      azurerm_container_app.backend.identity[0].type == "UserAssigned" &&
      azurerm_container_app.backend.identity[0].identity_ids == toset([azurerm_user_assigned_identity.backend.id]) &&
      azurerm_container_app.backend.registry[0].identity == azurerm_user_assigned_identity.backend.id &&
      azurerm_container_app.backend.registry[0].server == "crportaldeveus2mock.azurecr.io"
    )
    error_message = "Backend must pull with its user-assigned identity."
  }

  assert {
    condition = (
      azurerm_container_app.backend.template[0].min_replicas == 0 &&
      azurerm_container_app.backend.template[0].max_replicas == 2 &&
      azurerm_container_app.backend.template[0].container[0].cpu == 0.25 &&
      azurerm_container_app.backend.template[0].container[0].memory == "0.5Gi"
    )
    error_message = "Cheapest sizing: scale to zero, 0.25 vCPU / 0.5 GiB."
  }

  assert {
    condition = (
      local.backend_env["PORTAL_GATEWAY_BASE_URL"] == "https://apim-aigw-dev-eus2-mock.azure-api.net" &&
      local.backend_env["PORTAL_GATEWAY_APP_ID_URI"] == "api://00000000-0000-0000-0000-0000000000f2" &&
      local.backend_env["PORTAL_CLIENT_ID"] == "00000000-0000-0000-0000-0000000000f1" &&
      local.backend_env["PORTAL_TENANT_ID"] == "00000000-0000-0000-0000-00000000aaaa" &&
      local.backend_env["PORTAL_GATEWAY_KEY_VAULT_URL"] == "https://kv-aigw-dev-eus2-mock.vault.azure.net/" &&
      local.backend_env["PORTAL_GATEWAY_KEY_SECRET_NAME"] == "PORTAL-AGENT-KEY" &&
      endswith(local.backend_env["PORTAL_API_CENTER_RESOURCE_ID"], "/Microsoft.ApiCenter/services/apic-aigw-dev-eus2-mock") &&
      local.backend_env["PORTAL_COSMOS_ENDPOINT"] == "https://cosmos-portal-dev-eus2-mock.documents.azure.com:443/" &&
      local.backend_env["AZURE_CLIENT_ID"] == "00000000-0000-0000-0000-0000000000bf" &&
      local.backend_env["PORTAL_AGENT_API_KINDS"] == "a2a" &&
      local.backend_env["PORTAL_API_CENTER_WORKSPACE"] == "default"
    )
    error_message = "Backend settings must point at this environment's gateway, apps, Cosmos DB and identity."
  }

  assert {
    condition     = length([for e in azurerm_container_app.backend.template[0].container[0].env : e if e.secret_name != null]) == 0
    error_message = "The backend has no secrets: the contract key is read from Key Vault at run time."
  }

  # Static Web App + linked backend (portal ADR-0002, ADR-0101).
  assert {
    condition = (
      azurerm_static_web_app.this.sku_tier == "Standard" &&
      azurerm_static_web_app.this.preview_environments_enabled == false
    )
    error_message = "Static Web App must be Standard (linked backends) without preview environments."
  }

  assert {
    condition = (
      azapi_resource.linked_backend.type == "Microsoft.Web/staticSites/linkedBackends@2024-11-01" &&
      azapi_resource.linked_backend.parent_id == azurerm_static_web_app.this.id &&
      azapi_resource.linked_backend.body.properties.backendResourceId == azurerm_container_app.backend.id &&
      azapi_resource.linked_backend.body.properties.region == "eastus2"
    )
    error_message = "The container app must be the Static Web App's linked backend."
  }

  # Cosmos DB (portal ADR-0107).
  assert {
    condition = (
      azurerm_cosmosdb_account.this.local_authentication_enabled == false &&
      azurerm_cosmosdb_account.this.public_network_access_enabled == false &&
      azurerm_cosmosdb_account.this.access_key_metadata_writes_enabled == false &&
      azurerm_cosmosdb_account.this.network_acl_bypass_for_azure_services == false &&
      contains([for c in azurerm_cosmosdb_account.this.capabilities : c.name], "EnableServerless")
    )
    error_message = "Cosmos DB must be serverless, Entra-only and private."
  }

  assert {
    condition     = azurerm_cosmosdb_sql_container.conversations.partition_key_paths == tolist(["/userId"])
    error_message = "Conversations are partitioned by user."
  }

  assert {
    condition = (
      endswith(azurerm_cosmosdb_sql_role_assignment.backend.role_definition_id, "/sqlRoleDefinitions/00000000-0000-0000-0000-000000000002") &&
      azurerm_cosmosdb_sql_role_assignment.backend.scope == "${azurerm_cosmosdb_account.this.id}/dbs/portal" &&
      azurerm_cosmosdb_sql_role_assignment.backend.principal_id == "00000000-0000-0000-0000-0000000000be"
    )
    error_message = "Backend gets Cosmos DB Built-in Data Contributor on the portal database only."
  }

  assert {
    condition     = module.cosmos_private_endpoint.dns_managed_by_policy == true
    error_message = "The private endpoint's DNS zone group comes from policy."
  }

  assert {
    condition     = module.cosmos_private_endpoint.resource_id != null && module.cosmos_private_endpoint.name == local.names.cosmos_private_endpoint
    error_message = "Cosmos DB needs its private endpoint."
  }

  # Registry (portal ADR-0109).
  assert {
    condition = (
      azurerm_container_registry.this.sku == "Basic" &&
      azurerm_container_registry.this.admin_enabled == false &&
      azurerm_container_registry.this.anonymous_pull_enabled == false
    )
    error_message = "Registry: Basic, no admin user, no anonymous pull."
  }

  assert {
    condition = (
      azurerm_role_assignment.backend_acr_pull.role_definition_name == "AcrPull" &&
      azurerm_role_assignment.backend_acr_pull.principal_id == "00000000-0000-0000-0000-0000000000be" &&
      azurerm_role_assignment.pipeline_acr_push.role_definition_name == "AcrPush" &&
      azurerm_role_assignment.pipeline_acr_push.principal_id == "00000000-0000-0000-0000-0000000000ad"
    )
    error_message = "Backend pulls, the apply identity pushes."
  }

  # Monitoring (portal ADR-0110).
  assert {
    condition = (
      azurerm_application_insights.this.workspace_id == data.azapi_resource.trace_workspace.id &&
      azurerm_application_insights.this.local_authentication_enabled == false &&
      azurerm_application_insights.this.internet_ingestion_enabled == false
    )
    error_message = "Application Insights: trace workspace, Entra-only, private ingestion."
  }

  assert {
    condition = (
      azapi_resource.ampls_scoped_resource[0].parent_id == data.azapi_resource.ampls[0].id &&
      azapi_resource.ampls_scoped_resource[0].body.properties.linkedResourceId == azurerm_application_insights.this.id
    )
    error_message = "Application Insights must join the hub AMPLS."
  }

  assert {
    condition     = azurerm_role_assignment.backend_metrics_publisher.role_definition_name == "Monitoring Metrics Publisher"
    error_message = "Backend needs Monitoring Metrics Publisher for Entra-authenticated telemetry."
  }

  # Outputs used by the pipeline and the hand-over.
  assert {
    condition = (
      output.spa_config.clientId == "00000000-0000-0000-0000-0000000000f1" &&
      output.spa_config.apiScope == "api://00000000-0000-0000-0000-0000000000f1/access_as_user" &&
      output.spa_config.apiBaseUrl == "/api" &&
      output.spa_config.mockApi == false
    )
    error_message = "SPA runtime configuration."
  }

  assert {
    condition     = output.static_web_app.redirect_uri == "https://calm-sea-0a1b2c3d4.6.azurestaticapps.net/"
    error_message = "Redirect URI to register on app-portal-dev."
  }

  assert {
    condition     = output.backend.principal_id == "00000000-0000-0000-0000-0000000000be" && output.backend.image_repository == "crportaldeveus2mock.azurecr.io/portal-api"
    error_message = "Backend outputs."
  }
}

run "prod_environment" {
  command = plan

  variables {
    environment = "prod"
    backend     = { max_replicas = 3 }
  }

  assert {
    condition = alltrue([
      data.azurerm_resource_group.workload.name == "rg-portal-prod-eus2-001",
      data.azurerm_virtual_network.spoke.name == "vnet-portal-prod-eus2-001",
      data.azurerm_virtual_network.spoke.resource_group_name == "rg-portal-network-prod-eus2-001",
      azurerm_static_web_app.this.name == "stapp-portal-prod-eus2-001",
      azurerm_container_app.backend.name == "ca-portal-api-prod-eus2-001",
      local.gateway_subscription_id == "00000000-0000-0000-0000-0000000000a2",
      data.azapi_resource.trace_workspace.name == "log-aigw-trace-prod-eus2-001",
      data.azuread_application.gateway[0].display_name == "app-aigw-prod",
    ])
    error_message = "prod must use prod names and the prod gateway."
  }

  assert {
    condition     = azurerm_container_app.backend.template[0].max_replicas == 3 && azurerm_container_app.backend.tags["Environment"] == "prod"
    error_message = "prod sizing and tags."
  }

  assert {
    condition     = local.names.cosmos != "cosmos-portal-dev-eus2-${substr(sha256("00000000-0000-0000-0000-0000000000c3|portal|dev|eastus2"), 0, 4)}"
    error_message = "dev and prod in one subscription must get different globally unique names."
  }
}

run "explicit_ids_skip_the_lookups" {
  command = plan

  variables {
    entra = {
      portal_client_id  = "00000000-0000-0000-0000-0000000000e1"
      gateway_client_id = "00000000-0000-0000-0000-0000000000e2"
    }
    gateway    = { subscription_id = "00000000-0000-0000-0000-0000000000a9" }
    monitoring = { platform_subscription_id = "00000000-0000-0000-0000-0000000000b9" }
  }

  assert {
    condition = (
      length(data.azuread_application.portal) == 0 &&
      length(data.azuread_application.gateway) == 0 &&
      length(data.azurerm_subscriptions.by_name) == 0
    )
    error_message = "Given IDs must replace the Graph and subscription lookups."
  }

  assert {
    condition = (
      local.backend_env["PORTAL_CLIENT_ID"] == "00000000-0000-0000-0000-0000000000e1" &&
      local.backend_env["PORTAL_GATEWAY_APP_ID_URI"] == "api://00000000-0000-0000-0000-0000000000e2" &&
      data.azapi_resource.apim.parent_id == "/subscriptions/00000000-0000-0000-0000-0000000000a9/resourceGroups/rg-aigw-dev-eus2-001" &&
      data.azapi_resource.ampls[0].parent_id == "/subscriptions/00000000-0000-0000-0000-0000000000b9/resourceGroups/rg-hub-eus2-001"
    )
    error_message = "Given IDs must be used."
  }
}

run "without_ampls" {
  command = plan

  variables {
    monitoring = { ampls_enabled = false, internet_ingestion_enabled = true }
  }

  assert {
    condition     = length(data.azapi_resource.ampls) == 0 && length(azapi_resource.ampls_scoped_resource) == 0 && azurerm_application_insights.this.internet_ingestion_enabled == true
    error_message = "Without the AMPLS: no lookup, no scoped resource, public ingestion."
  }
}

run "without_ampls_needs_internet_ingestion" {
  command = plan

  variables {
    monitoring = { ampls_enabled = false }
  }

  expect_failures = [var.monitoring]
}

run "explicit_subnet_prefixes_for_a_non_22_spoke" {
  command = plan

  override_data {
    target = data.azurerm_virtual_network.spoke
    values = {
      id            = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-network-dev-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-portal-dev-eus2-001"
      address_space = ["10.100.80.0/23"]
    }
  }

  variables {
    subnet_address_prefixes = { container_apps = "10.100.80.0/24", private_endpoints = "10.100.81.0/26" }
  }

  assert {
    condition     = module.subnet_container_apps.address_prefix == "10.100.80.0/24" && module.subnet_private_endpoints.address_prefix == "10.100.81.0/26"
    error_message = "Given subnet ranges must be used."
  }
}

run "a_non_22_spoke_needs_explicit_prefixes" {
  command = plan

  override_data {
    target = data.azurerm_virtual_network.spoke
    values = {
      id            = "/subscriptions/00000000-0000-0000-0000-0000000000c3/resourceGroups/rg-portal-network-dev-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-portal-dev-eus2-001"
      address_space = ["10.100.80.0/23"]
    }
  }

  expect_failures = [data.azurerm_virtual_network.spoke]
}

run "gateway_subscription_must_be_visible" {
  command = plan

  override_data {
    target = data.azurerm_subscriptions.by_name
    values = { subscriptions = [] }
  }

  expect_failures = [data.azapi_resource.apim, data.azapi_resource.ampls]
}

run "rejects_unknown_environment" {
  command = plan

  variables {
    environment = "test"
  }

  expect_failures = [var.environment]
}

run "rejects_inconsistent_replicas" {
  command = plan

  variables {
    backend = { min_replicas = 3, max_replicas = 2 }
  }

  expect_failures = [var.backend]
}

run "rejects_bad_agent_kinds" {
  command = plan

  variables {
    agent_catalogue = { api_kinds = [] }
  }

  expect_failures = [var.agent_catalogue]
}

run "rejects_bad_client_ids" {
  command = plan

  variables {
    entra = { portal_client_id = "app-portal-dev" }
  }

  expect_failures = [var.entra]
}
