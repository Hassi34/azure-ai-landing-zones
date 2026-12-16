# Hosting (portal ADR-0002, ADR-0007, ADR-0101, ADR-0108):
#   Static Web App (Standard) ── /api/* ──► linked backend: the container app (external ingress, but its
#   "Azure Static Web Apps (Linked)" identity provider admits only traffic proxied by the Static Web App)
#   Container Apps environment: workload profiles, Consumption only, VNet-integrated in the spoke; egress
#   through the hub firewall to the internal gateway.

resource "azurerm_container_app_environment" "this" {
  name                = local.names.container_app_environment
  location            = var.location
  resource_group_name = data.azurerm_resource_group.workload.name

  infrastructure_subnet_id       = module.subnet_container_apps.subnet_id
  internal_load_balancer_enabled = false # Static Web Apps can't reach a network-isolated backend
  public_network_access          = "Enabled"
  zone_redundancy_enabled        = false
  # Console and system logs go to Azure Monitor; the platform's diagnostic-settings policy routes them to
  # the central workspace. No workspace of the portal's own.
  logs_destination = "azure-monitor"

  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }

  tags = local.tags

  lifecycle {
    # Azure names the managed infrastructure group (ME_…, exempt from the tag policy).
    ignore_changes = [infrastructure_resource_group_name]
  }
}

locals {
  backend_port = 8000

  # Backend settings (app/backend/portal_api/settings.py); none is a secret.
  backend_env = {
    PORTAL_TENANT_ID                      = data.azurerm_client_config.current.tenant_id
    PORTAL_CLIENT_ID                      = local.portal_client_id
    PORTAL_GATEWAY_BASE_URL               = local.gateway_url
    PORTAL_GATEWAY_APP_ID_URI             = "api://${local.gateway_client_id}"
    PORTAL_GATEWAY_KEY_VAULT_URL          = local.gateway_vault_url
    PORTAL_GATEWAY_KEY_SECRET_NAME        = var.gateway.key_secret_name
    PORTAL_API_CENTER_RESOURCE_ID         = data.azapi_resource.api_center.id
    PORTAL_API_CENTER_WORKSPACE           = var.agent_catalogue.workspace
    PORTAL_AGENT_API_KINDS                = join(",", var.agent_catalogue.api_kinds)
    PORTAL_CONVERSATION_STORE             = "cosmos"
    PORTAL_COSMOS_ENDPOINT                = azurerm_cosmosdb_account.this.endpoint
    PORTAL_COSMOS_DATABASE                = local.cosmos.database
    PORTAL_COSMOS_CONTAINER               = local.cosmos.container
    AZURE_CLIENT_ID                       = azurerm_user_assigned_identity.backend.client_id
    APPLICATIONINSIGHTS_CONNECTION_STRING = azurerm_application_insights.this.connection_string
  }
}

resource "azurerm_container_app" "backend" {
  name                         = local.names.container_app
  container_app_environment_id = azurerm_container_app_environment.this.id
  resource_group_name          = data.azurerm_resource_group.workload.name
  revision_mode                = "Single"
  workload_profile_name        = "Consumption"

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.backend.id]
  }

  registry {
    server   = azurerm_container_registry.this.login_server
    identity = azurerm_user_assigned_identity.backend.id
  }

  ingress {
    external_enabled           = true
    target_port                = local.backend_port
    transport                  = "auto"
    allow_insecure_connections = false

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    min_replicas = var.backend.min_replicas
    max_replicas = var.backend.max_replicas

    container {
      name   = "api"
      image  = var.backend.image
      cpu    = var.backend.cpu
      memory = var.backend.memory

      dynamic "env" {
        for_each = local.backend_env
        content {
          name  = env.key
          value = env.value
        }
      }

      startup_probe {
        transport               = "HTTP"
        port                    = local.backend_port
        path                    = "/healthz"
        interval_seconds        = 5
        failure_count_threshold = 12
      }

      liveness_probe {
        transport        = "HTTP"
        port             = local.backend_port
        path             = "/healthz"
        interval_seconds = 30
      }

      readiness_probe {
        transport        = "HTTP"
        port             = local.backend_port
        path             = "/healthz"
        interval_seconds = 10
      }
    }

    http_scale_rule {
      name                = "http-requests"
      concurrent_requests = tostring(var.backend.concurrent_requests)
    }
  }

  tags = local.tags

  lifecycle {
    # The app pipeline deploys images (portal ADR-0115); the first revision runs the placeholder.
    ignore_changes = [template[0].container[0].image]
  }

  depends_on = [azurerm_role_assignment.backend_acr_pull]
}

resource "azurerm_static_web_app" "this" {
  name                = local.names.static_web_app
  location            = var.location
  resource_group_name = data.azurerm_resource_group.workload.name
  sku_tier            = "Standard" # linked backends need Standard
  sku_size            = "Standard"

  preview_environments_enabled       = false # linked backends don't serve preview environments
  configuration_file_changes_enabled = true
  public_network_access_enabled      = true

  tags = local.tags
}

# "Bring your own API": /api/* on the Static Web App is proxied to the container app, and Azure adds the
# "Azure Static Web Apps (Linked)" identity provider to the container app so it admits only that traffic.
# The link owns the container app's authConfigs; Terraform must not manage them.
resource "azapi_resource" "linked_backend" {
  type      = "Microsoft.Web/staticSites/linkedBackends@2024-11-01"
  name      = "backend"
  parent_id = azurerm_static_web_app.this.id

  body = {
    properties = {
      backendResourceId = azurerm_container_app.backend.id
      region            = var.location
    }
  }
}
