# =============================================================================
# foundry: the environment's Microsoft Foundry account (kind AIServices) with its model deployments, reachable only
# through its private endpoint in the hub (ADR-009, ADR-014, ADR-018). Keyless: local auth off, so the gateway calls
# it with its managed identity (roles granted by the gateway stack, which owns that identity).
# =============================================================================

resource "azurerm_cognitive_account" "this" {
  #checkov:skip=CKV2_AZURE_22:Lab compromise "Secrets" (ADR-013): no Key Vault, so Microsoft-managed keys; production uses a customer-managed key in Key Vault.
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group_name
  kind                = "AIServices"
  sku_name            = "S0"
  tags                = var.tags

  # Required for a private endpoint and for Entra ID authentication; ForceNew once set.
  custom_subdomain_name = var.name

  local_auth_enabled            = false # Azure Policy 71ef260a denies key access (ADR-036)
  public_network_access_enabled = false # Azure Policy 037eea7a denies public access (ADR-036, T10)

  network_acls {
    default_action = "Deny"
    # No trusted-service bypass: nothing in the lab reaches the account except through its private endpoint.
    bypass = "None"
  }

  # Data exfiltration guard: the account may not call out to any host (no "on your data" sources in the lab). Model
  # calls work with outbound access restricted and no FQDNs. verify on the first deployment: Content Safety calls do
  # too (T6).
  outbound_network_access_restricted = true
  fqdns                              = []

  identity {
    type = "SystemAssigned"
  }
}

# Deployments that share an account are written one after another by the provider, which avoids 409 "Another
# operation is being performed on the parent resource" (Citadel serialises deployments for the same reason; should it
# appear, apply with -parallelism=1).
resource "azurerm_cognitive_deployment" "this" {
  for_each = var.deployments

  name                   = each.key
  cognitive_account_id   = azurerm_cognitive_account.this.id
  rai_policy_name        = each.value.rai_policy_name
  version_upgrade_option = each.value.version_upgrade_option

  model {
    format  = each.value.model_format
    name    = each.value.model_name
    version = each.value.model_version
  }

  sku {
    name     = each.value.sku_name
    capacity = each.value.capacity
  }
}

resource "azurerm_private_endpoint" "account" {
  name                          = var.private_endpoint.name
  location                      = var.location
  resource_group_name           = var.resource_group_name
  subnet_id                     = var.private_endpoint.subnet_id
  custom_network_interface_name = "${var.private_endpoint.name}-nic"
  tags                          = var.tags

  private_service_connection {
    name                           = "psc-${var.name}"
    private_connection_resource_id = azurerm_cognitive_account.this.id
    subresource_names              = ["account"]
    is_manual_connection           = false
  }

  # All three Foundry zones in one group: the models (openai), Content Safety (cognitiveservices) and the Foundry
  # endpoint (services.ai) resolve privately from the hub.
  private_dns_zone_group {
    name                 = "aif-dns-group"
    private_dns_zone_ids = var.private_endpoint.private_dns_zone_ids
  }
}

resource "azurerm_private_endpoint_application_security_group_association" "account" {
  private_endpoint_id           = azurerm_private_endpoint.account.id
  application_security_group_id = var.private_endpoint.application_security_group_id
}

# Azure keeps a resource's diagnostic settings when the resource is deleted outside Terraform (a resource group deleted
# by hand, an interrupted teardown) and attaches them again to a new resource with the same name, so creating ours
# fails with "already exists" (the first lab rebuild did). Once per created account, any setting with our name is
# deleted first; with none left over, Azure answers 204 and nothing changes. The contributor right of the apply
# identity on the resource group covers it.
resource "azapi_resource_action" "clear_leftover_diagnostic_setting" {
  type        = "Microsoft.Insights/diagnosticSettings@2021-05-01-preview"
  resource_id = "${azurerm_cognitive_account.this.id}/providers/Microsoft.Insights/diagnosticSettings/diag-${var.name}"
  method      = "DELETE"
}

resource "azurerm_monitor_diagnostic_setting" "account" {
  name                           = "diag-${var.name}"
  target_resource_id             = azurerm_cognitive_account.this.id
  log_analytics_workspace_id     = var.log_analytics_workspace_id
  log_analytics_destination_type = "Dedicated"

  dynamic "enabled_log" {
    for_each = toset(var.diagnostic_log_category_groups)
    content {
      category_group = enabled_log.value
    }
  }

  enabled_metric {
    category = "AllMetrics"
  }

  depends_on = [azapi_resource_action.clear_leftover_diagnostic_setting]

  # If the clean-up ever runs again (a new account, a changed API version), it deletes this setting too: make it again.
  lifecycle {
    replace_triggered_by = [azapi_resource_action.clear_leftover_diagnostic_setting]
  }
}
