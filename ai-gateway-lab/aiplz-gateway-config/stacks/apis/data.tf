# Everything below is owned by aiplz-platform and found by its deterministic name (modules/naming): no remote state.

data "azurerm_api_management" "this" {
  name                = local.names.apim
  resource_group_name = local.names.resource_groups.gateway
}

data "azurerm_cognitive_account" "foundry" {
  name                = local.names.foundry_account
  resource_group_name = local.names.resource_groups.ai_services
}

# The optional de-identification service (ADR-048), created by aiplz-platform/stacks/ai-services when deid_enabled.
# Its URL is generated (<id>.api.<region>.deid.azure.com), so it is read from the service, not built from the name.
data "azapi_resource" "deid" {
  count = var.deid_enabled ? 1 : 0

  type                   = "Microsoft.HealthDataAIServices/deidServices@2024-09-20"
  resource_id            = "/subscriptions/${var.subscription_id}/resourceGroups/${local.names.resource_groups.ai_services}/providers/Microsoft.HealthDataAIServices/deidServices/${local.names.deid_service}"
  response_export_values = ["properties.serviceUrl"]

  lifecycle {
    postcondition {
      condition     = can(regex("^https://[a-z0-9.-]+\\.deid\\.azure\\.com/?$", self.output.properties.serviceUrl))
      error_message = "The de-identification service has no https://<id>.api.<region>.deid.azure.com service URL."
    }
  }
}
