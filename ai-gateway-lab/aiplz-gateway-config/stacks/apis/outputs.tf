output "api_id" {
  description = "Resource ID of the azure-openai API (the private entrance)."
  value       = module.api[local.api.name].id
}

output "foundry_api_id" {
  description = "Resource ID of the azure-openai-foundry API (the Foundry entrance, ADR-050); null where foundry_agents_enabled is false."
  value       = try(module.api["${local.api.name}-foundry"].id, null)
}

output "gateway_url" {
  description = "Base URL apps use as azure_endpoint (the gateway host); the API lives under /openai."
  value       = data.azurerm_api_management.this.gateway_url
}

output "foundry_connection_target" {
  description = "Target of a Foundry project's ApiManagement connection: the gateway URL plus /foundry/openai (the connection is created by stacks/onboarding, ADR-053); null where the Foundry entrance is off."
  value       = var.foundry_agents_enabled ? "${data.azurerm_api_management.this.gateway_url}/foundry/${local.api.path}" : null
}

output "operations" {
  description = "Published operations, the same on both entrances: chat completions and embeddings only (ADR-039)."
  value       = module.api[local.api.name].operations
}

output "registered_apps" {
  description = "Apps in the caller registries: exactly the onboarding/<env>/*.yaml files present (each in the registry of its kind's entrance)."
  value       = local.apps
}

output "shared_fragments" {
  description = "Shared policy fragment IDs owned by this stack."
  value       = sort(keys(module.shared_fragment))
}

output "backends" {
  description = "Backend IDs owned by this stack."
  value       = sort(keys(module.backend))
}

output "api_policy_xml" {
  description = "The rendered policy of the private API (golden-file tested)."
  value       = local.api_policy_xml
}

output "foundry_api_policy_xml" {
  description = "The rendered policy of the Foundry entrance (golden-file tested); null where it is off."
  value       = try(local.api_policies["${local.api.name}-foundry"], null)
}

output "gateway_access" {
  description = "Product of each onboarded agent and the API it opens (ADR-053); the built-in all-access subscription this stack suspends (null: left alone)."
  value = {
    products                = local.product_apis
    all_access_subscription = var.all_access_subscription_id
  }
}
