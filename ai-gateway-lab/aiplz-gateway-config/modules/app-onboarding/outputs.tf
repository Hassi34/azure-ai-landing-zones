output "fragment_id" {
  description = "Resource ID of the app-<app> policy fragment."
  value       = module.fragment.id
}

output "fragment_name" {
  description = "Fragment ID the caller registry includes (app-<app>)."
  value       = module.fragment.name
}

output "data_protection" {
  description = "The app's effective data protection (ADR-048): data_classification, pii_mode (the classification's default unless the app chose another), detector, extra_categories, log_content."
  value       = local.data_protection
}

output "fragment_xml" {
  description = "The rendered app-<app> fragment (golden-file tested)."
  value       = local.fragment_xml
}

output "entrance" {
  description = "The entrance the app's callers are admitted on (ADR-050): private (/openai) for kind app, foundry (/foundry/openai) for kind foundry-project."
  value       = local.entrance
}

output "gateway_access" {
  description = "The agent's gateway access (ADR-053): product and subscription names (never a key), the API kind the apis stack links the product to, and where the key is delivered (the Key Vault secret's ID for kind app, the connection's ID for kind foundry-project)."
  value = {
    product        = azurerm_api_management_product.this.product_id
    subscription   = azapi_resource.subscription.name
    caller_kind    = var.app.kind
    key_secret_id  = local.key_secret_id
    connection_id  = one(azapi_resource.foundry_connection[*].id)
    key_header     = var.gateway_access.key_header
    rotation_days  = var.key_rotation_days
    key_generation = var.app.key_generation
  }
}

output "names" {
  description = "Names of the objects this module creates: the fragment (app-<app>), the product and subscription (aiplz-<app>) and the key's secret (aiplz-gateway-key-<app>, kind app only)."
  value       = local.names
}
