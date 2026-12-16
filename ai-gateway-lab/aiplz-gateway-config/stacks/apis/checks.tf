# Early warnings (never errors: a pull request that adds an app is planned before its fragment exists).

check "platform_named_values_exist" {
  data "azapi_resource_list" "named_values" {
    type                   = "Microsoft.ApiManagement/service/namedValues@2024-05-01"
    parent_id              = data.azurerm_api_management.this.id
    response_export_values = { names = "value[].name" }
  }

  assert {
    condition     = length(setsubtract(local.required_named_values, try(data.azapi_resource_list.named_values.output.names, []))) == 0
    error_message = "APIM lacks named values from aiplz-platform/stacks/gateway (${join(", ", local.required_named_values)}): apply the platform gateway stack first, or the policy save fails."
  }
}

# The usage pipeline's logger belongs to aiplz-platform/stacks/gateway (ADR-051): a policy naming a missing logger
# cannot be saved.
check "usage_logger_exists" {
  data "azapi_resource_list" "loggers" {
    type                   = "Microsoft.ApiManagement/service/loggers@2024-05-01"
    parent_id              = data.azurerm_api_management.this.id
    response_export_values = { names = "value[].name" }
  }

  assert {
    condition     = !var.usage_pipeline_enabled || contains(try(data.azapi_resource_list.loggers.output.names, []), local.names.usage_pipeline.apim_logger)
    error_message = "usage_pipeline_enabled is true but APIM has no ${local.names.usage_pipeline.apim_logger}: set usage_pipeline_enabled in aiplz-platform's network, monitoring and gateway tfvars and run the platform CD first."
  }
}

check "app_fragments_exist" {
  data "azapi_resource_list" "fragments" {
    type                   = "Microsoft.ApiManagement/service/policyFragments@2024-05-01"
    parent_id              = data.azurerm_api_management.this.id
    response_export_values = { names = "value[].name" }
  }

  assert {
    condition     = length(setsubtract([for app in local.apps : "app-${app}"], try(data.azapi_resource_list.fragments.output.names, []))) == 0
    error_message = "Some app-<app> fragments do not exist yet: apply each app's stacks/onboarding state before this stack (pipelines do)."
  }
}

# Each agent's product (aiplz-<app>, its gateway key's scope) comes from its onboarding state (ADR-053); this stack only
# links it to the agent's entrance, which fails for a product that does not exist yet.
check "app_products_exist" {
  data "azapi_resource_list" "products" {
    type                   = "Microsoft.ApiManagement/service/products@2024-05-01"
    parent_id              = data.azurerm_api_management.this.id
    response_export_values = { names = "value[].name" }
  }

  assert {
    condition     = length(setsubtract([for link in values(local.product_apis) : link.product], try(data.azapi_resource_list.products.output.names, []))) == 0
    error_message = "Some aiplz-<app> products do not exist yet: apply each app's stacks/onboarding state before this stack (pipelines do), or linking them to their API fails."
  }
}

check "someone_is_onboarded" {
  assert {
    condition     = length(local.apps) > 0
    error_message = "No onboarding file in ${var.onboarding_dir}: every caller will get 403 caller_not_onboarded."
  }
}
