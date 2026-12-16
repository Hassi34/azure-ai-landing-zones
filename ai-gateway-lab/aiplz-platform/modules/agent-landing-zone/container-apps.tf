# =============================================================================
# The landing zone's own Log Analytics workspace (ADR-031) and, while runtime_enabled, the internal Container
# Apps environment, shared by the workload's container agents (ADR-052). Their telemetry (OpenTelemetry) goes to the
# platform's App Insights instead (telemetry.tf, ADR-049).
# =============================================================================

resource "azurerm_log_analytics_workspace" "this" {
  name                = local.names.log_analytics_workspace
  location            = var.location
  resource_group_name = var.resource_group_name
  sku                 = "PerGB2018"
  retention_in_days   = var.log_analytics_retention_days
  tags                = local.tags

  # Container Apps' log-analytics destination authenticates with the workspace's shared key, so local
  # authentication stays on here (the platform workspace has it off); the console logs arrive in
  # ContainerAppConsoleLogs_CL, where the smoke job reads them.
  local_authentication_enabled = true
}

resource "azurerm_container_app_environment" "this" {
  count = var.runtime_enabled ? 1 : 0

  name                               = local.names.container_app_env
  location                           = var.location
  resource_group_name                = var.resource_group_name
  infrastructure_subnet_id           = azurerm_subnet.container_apps.id
  infrastructure_resource_group_name = local.names.container_app_env_infrastructure_resource_group
  internal_load_balancer_enabled     = true
  zone_redundancy_enabled            = false
  logs_destination                   = "log-analytics"
  log_analytics_workspace_id         = azurerm_log_analytics_workspace.this.id
  tags                               = local.tags

  # A workload-profile environment (Consumption only): the only kind that accepts a /27-/26 delegated subnet
  # and an internal load balancer without a /23.
  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }

  # The NSG must be in place before the environment's infrastructure starts pulling system images.
  depends_on = [
    azurerm_subnet_network_security_group_association.container_apps,
    azurerm_network_security_rule.this,
  ]
}
