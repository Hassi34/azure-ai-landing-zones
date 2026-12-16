output "id" {
  description = "Resource ID of the Foundry account (scope of the gateway identity's roles)."
  value       = azurerm_cognitive_account.this.id
}

output "name" {
  description = "Name of the Foundry account."
  value       = azurerm_cognitive_account.this.name
}

output "endpoint" {
  description = "Account endpoint (https://<name>.cognitiveservices.azure.com/): the Content Safety backend URL."
  value       = azurerm_cognitive_account.this.endpoint
}

output "openai_endpoint" {
  description = "Azure OpenAI endpoint of the same account: the model backend URL."
  value       = "https://${azurerm_cognitive_account.this.custom_subdomain_name}.openai.azure.com/"
}

output "principal_id" {
  description = "Object ID of the account's system-assigned identity."
  value       = azurerm_cognitive_account.this.identity[0].principal_id
}

output "deployment_names" {
  description = "Names of the model deployments (what callers put in the URL)."
  value       = sort(keys(azurerm_cognitive_deployment.this))
}

output "private_endpoint_id" {
  description = "Resource ID of the account's private endpoint."
  value       = azurerm_private_endpoint.account.id
}
