output "foundry_account_id" {
  description = "Resource ID of aif-aiplz-<env>-eus2-<suffix>."
  value       = module.foundry.id
}

output "foundry_account_name" {
  description = "Name of the Foundry account (gateway-config looks it up by this name)."
  value       = module.foundry.name
}

output "foundry_endpoint" {
  description = "Account endpoint (Content Safety backend)."
  value       = module.foundry.endpoint
}

output "foundry_openai_endpoint" {
  description = "Azure OpenAI endpoint of the account (model backend)."
  value       = module.foundry.openai_endpoint
}

output "deployment_names" {
  description = "Model deployment names (onboarding files' models must be a subset)."
  value       = module.foundry.deployment_names
}

output "deid_service_name" {
  description = "Name of the de-identification service (null when deid_enabled is false); gateway-config finds it by this name."
  value       = one(module.deid[*].name)
}

output "deid_service_url" {
  description = "Service URL of the de-identification service (null when deid_enabled is false)."
  value       = one(module.deid[*].service_url)
}
