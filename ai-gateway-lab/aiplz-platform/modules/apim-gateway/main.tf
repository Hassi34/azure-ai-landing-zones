# =============================================================================
# apim-gateway: the environment's AI gateway (ADR-005, ADR-006, ADR-035). APIM Standard v2 with outbound VNet
# integration (snet-apim-out) and an inbound private endpoint (snet-pe, privatelink.azure-api.net), its system
# identity's roles, telemetry (logger, global diagnostic with metrics, diagnostic setting) and the four named values
# aiplz-gateway-config reads. APIs, backends and policies belong to aiplz-gateway-config.
# =============================================================================

# -----------------------------------------------------------------------------
# Two-pass close (ADR-035, the AI Citadel way). Azure rejects creating a v2 service with public network access
# disabled (ActivateServiceWithPrivateEndpointAccessNotAllowed) and disabling it needs an approved private endpoint.
# The probe below finds out whether the service already exists: pass 1 creates it open (and its private endpoint),
# pass 2 (the same stack applied again) sets it as the switch wants: closed, or kept on for the Foundry entrance
# (foundry_agents_enabled, ADR-050); later runs keep it that way.
# -----------------------------------------------------------------------------

data "azapi_resource" "existing" {
  type                   = "Microsoft.ApiManagement/service@2024-05-01"
  resource_id            = "/subscriptions/${var.subscription_id}/resourceGroups/${var.resource_group_name}/providers/Microsoft.ApiManagement/service/${var.name}"
  ignore_not_found       = true
  response_export_values = ["properties.publicNetworkAccess"]
}

locals {
  apim_exists                   = data.azapi_resource.existing.exists
  public_network_access_enabled = !local.apim_exists || var.public_network_access_enabled
}

resource "azurerm_api_management" "this" {
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group_name
  publisher_name      = var.publisher_name
  publisher_email     = var.publisher_email
  sku_name            = var.sku_name
  tags                = var.tags

  public_network_access_enabled = local.public_network_access_enabled

  # Standard v2 outbound VNet integration: "External" plus the delegated subnet ("Internal" is not supported on
  # StandardV2). Inbound traffic comes through the private endpoint below.
  virtual_network_type = "External"
  virtual_network_configuration {
    subnet_id = var.outbound_subnet_id
  }

  identity {
    type = "SystemAssigned"
  }

  # Legacy protocols and weak ciphers off (TLS 1.2+ only), as Citadel's hardened customProperties.
  security {
    frontend_ssl30_enabled                              = false
    frontend_tls10_enabled                              = false
    frontend_tls11_enabled                              = false
    backend_ssl30_enabled                               = false
    backend_tls10_enabled                               = false
    backend_tls11_enabled                               = false
    triple_des_ciphers_enabled                          = false
    tls_ecdhe_ecdsa_with_aes128_cbc_sha_ciphers_enabled = false
    tls_ecdhe_ecdsa_with_aes256_cbc_sha_ciphers_enabled = false
    tls_ecdhe_rsa_with_aes128_cbc_sha_ciphers_enabled   = false
    tls_ecdhe_rsa_with_aes256_cbc_sha_ciphers_enabled   = false
    tls_rsa_with_aes128_cbc_sha256_ciphers_enabled      = false
    tls_rsa_with_aes128_cbc_sha_ciphers_enabled         = false
    tls_rsa_with_aes128_gcm_sha256_ciphers_enabled      = false
    tls_rsa_with_aes256_cbc_sha256_ciphers_enabled      = false
    tls_rsa_with_aes256_cbc_sha_ciphers_enabled         = false
    tls_rsa_with_aes256_gcm_sha384_ciphers_enabled      = false
  }

  timeouts {
    create = "90m"
    update = "90m"
    delete = "90m"
  }

  lifecycle {
    precondition {
      condition     = startswith(lower(var.outbound_subnet_id), lower("/subscriptions/${var.subscription_id}/"))
      error_message = "The integration subnet must be in the service's subscription (Microsoft: same subscription and region)."
    }
    precondition {
      condition     = lower(var.outbound_subnet_id) != lower(var.private_endpoint.subnet_id)
      error_message = "The integration subnet is dedicated to this instance: the private endpoint needs another subnet (snet-pe)."
    }
    precondition {
      condition     = join("/", slice(split("/", lower(var.outbound_subnet_id)), 0, 9)) == join("/", slice(split("/", lower(var.private_endpoint.subnet_id)), 0, 9))
      error_message = "The integration subnet and the private endpoint subnet must be in the same (hub) VNet."
    }
  }
}

# Visible in the plan and the pipeline log: pass 1 leaves the gateway open until the stack is applied again. A gateway
# that is meant to stay open (the Foundry entrance, ADR-050) passes this check on every pass.
check "gateway_closed_after_this_apply" {
  assert {
    condition     = local.public_network_access_enabled == var.public_network_access_enabled
    error_message = "Pass 1 (ADR-035): ${var.name} is created with public network access on, because Azure refuses to create a v2 service closed. Apply the gateway stack again (pass 2) to close it."
  }
}

# -----------------------------------------------------------------------------
# Inbound private endpoint (subresource "Gateway", case-sensitive) in snet-pe; Azure's CNAME into
# privatelink.azure-api.net makes the gateway's own host name resolve to it from every linked VNet (ADR-014).
# -----------------------------------------------------------------------------

resource "azurerm_private_endpoint" "gateway" {
  name                          = var.private_endpoint.name
  location                      = var.location
  resource_group_name           = var.resource_group_name
  subnet_id                     = var.private_endpoint.subnet_id
  custom_network_interface_name = "${var.private_endpoint.name}-nic"
  tags                          = var.tags

  private_service_connection {
    name                           = "psc-${var.name}"
    private_connection_resource_id = azurerm_api_management.this.id
    subresource_names              = ["Gateway"]
    is_manual_connection           = false
  }

  private_dns_zone_group {
    name                 = "apim-dns-group"
    private_dns_zone_ids = [var.private_endpoint.private_dns_zone_id]
  }
}

# nsg-pe rule 100 allows the environment's apps to this ASG, so the rule stays right when the endpoint's IP changes.
resource "azurerm_private_endpoint_application_security_group_association" "gateway" {
  private_endpoint_id           = azurerm_private_endpoint.gateway.id
  application_security_group_id = var.private_endpoint.application_security_group_id
}
