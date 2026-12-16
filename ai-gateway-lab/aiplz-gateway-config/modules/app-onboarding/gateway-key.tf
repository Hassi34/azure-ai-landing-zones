# =============================================================================
# The agent's gateway key (ADR-053): an APIM product and subscription of its own, on top of its Entra identity.
#
#   product       aiplz-<app>: subscription required, no approval, published. The apis stack links it to the API of
#                 the agent's kind (azure-openai or azure-openai-foundry), so the key opens that entrance only.
#   subscription  aiplz-<app>, scoped to the product: its primary key is the agent's gateway key (header api-key).
#                 The app fragment refuses a call whose key is not this subscription's (403 subscription_mismatch):
#                 a key alone is not an identity (learn.microsoft.com/azure/api-management/
#                 authentication-authorization-overview), so both must belong to the same onboarded agent.
#   rotation      every 60 days (time_rotating) or when the onboarding file raises key_generation: APIM regenerates
#                 the primary key, then this state delivers the new one. The agents re-read it on 401
#                 subscription_key_invalid.
#   delivery      kind app: the secret aiplz-gateway-key-<app> in the landing zone's Key Vault, written through the ARM
#                 management plane (the vault is private; its firewall applies to the data plane only), with Key Vault
#                 Secrets User for each caller on that secret alone. kind foundry-project: the project's gateway
#                 connection, which sends the key as its api-key header.
#
# The key never enters state or plan: the subscription is an azapi resource (a GET returns no keys), the key is read
# by an ephemeral listSecrets action and written only to write-only arguments (sensitive_body), as AI Citadel does
# (terraform-ai-gateway-landing-zone modules/access-contract).
# =============================================================================

locals {
  apim_parts = try(regex("^/subscriptions/[^/]+/resourceGroups/([^/]+)/providers/Microsoft\\.ApiManagement/service/([^/]+)$", var.api_management_id), ["", ""])
  apim = {
    resource_group_name = local.apim_parts[0]
    name                = local.apim_parts[1]
  }

  key_secret_id = var.app.kind == "app" ? "${var.key_vault_id}/secrets/${local.names.key_secret}" : null

  # Rewrites the key wherever it is delivered whenever APIM issues a new one (terraform_data.key_roll is replaced).
  key_version = terraform_data.key_roll.id
}

resource "azurerm_api_management_product" "this" {
  product_id            = local.names.product
  api_management_name   = local.apim.name
  resource_group_name   = local.apim.resource_group_name
  display_name          = local.names.product
  description           = "Gateway access of ${var.app.name} (${var.environment}, onboarding kind ${var.app.kind}): its subscription key opens the ${local.entrance} entrance, together with an Entra token of one of its callers (aiplz-gateway-config/stacks/onboarding, ADR-053)."
  subscription_required = true
  approval_required     = false
  published             = true
}

# azapi, not azurerm: azurerm_api_management_subscription keeps both keys in state.
resource "azapi_resource" "subscription" {
  type      = "Microsoft.ApiManagement/service/subscriptions@2024-05-01"
  name      = local.names.subscription
  parent_id = var.api_management_id

  body = {
    properties = {
      displayName  = local.names.subscription
      scope        = "${var.api_management_id}/products/${azurerm_api_management_product.this.product_id}"
      state        = "active" # an ARM-created subscription is otherwise "submitted"
      allowTracing = false
    }
  }

  response_export_values = []
}

# The rotation clock. A rotation or a higher key_generation replaces key_roll, which regenerates the primary key.
resource "time_rotating" "key" {
  rotation_days = var.key_rotation_days
}

resource "terraform_data" "key_roll" {
  input = {
    rotation       = time_rotating.key.id
    key_generation = var.app.key_generation
  }
}

resource "azapi_resource_action" "regenerate_key" {
  type        = "Microsoft.ApiManagement/service/subscriptions@2024-05-01"
  resource_id = azapi_resource.subscription.id
  action      = "regeneratePrimaryKey"
  method      = "POST"

  response_export_values = []

  lifecycle {
    replace_triggered_by = [terraform_data.key_roll]
  }
}

# The current primary key, read without storing it. The no-op suffix (AI Citadel) makes the resource ID unknown while
# the key is being regenerated, so the key is read at apply time, after the regeneration.
ephemeral "azapi_resource_action" "key" {
  type                   = "Microsoft.ApiManagement/service/subscriptions@2024-05-01"
  resource_id            = "${azapi_resource.subscription.id}${substr(jsonencode(azapi_resource_action.regenerate_key.output), 0, 0)}"
  action                 = "listSecrets"
  method                 = "POST"
  response_export_values = ["primaryKey"]
}

# ------------------------------------------------------------------ kind app: the landing zone's Key Vault
# A PUT on the management plane (Microsoft.KeyVault/vaults/secrets: create or update), so the private vault needs no
# network path from the pipeline. There is no management-plane DELETE: offboarding leaves the dead key (its
# subscription is gone) and re-onboarding overwrites it. exp marks the key's end of life (rotation + validity).
resource "azapi_resource_action" "key_secret" {
  count = var.app.kind == "app" ? 1 : 0

  type        = "Microsoft.KeyVault/vaults/secrets@2023-07-01"
  resource_id = local.key_secret_id
  method      = "PUT"

  body = {
    tags = {
      app            = var.app.name
      apim-product   = local.names.product
      key-generation = tostring(var.app.key_generation)
      managed-by     = "aiplz-gateway-config"
    }
    properties = {
      contentType = "APIM subscription key of ${local.names.subscription} (header ${var.gateway_access.key_header})"
      attributes = {
        enabled = true
        exp     = time_rotating.key.unix + var.key_validity_days * 86400
      }
    }
  }

  # Write-only: merged into the request, never stored in state or shown in a plan.
  sensitive_body = {
    properties = {
      value = ephemeral.azapi_resource_action.key.output.primaryKey
    }
  }
  sensitive_body_version = {
    "properties.value" = local.key_version
  }

  response_export_values = []

  lifecycle {
    replace_triggered_by = [terraform_data.key_roll]
  }
}

# Each caller reads its own app's key and nothing else (the secret's scope). Assigned after the secret exists.
resource "azurerm_role_assignment" "key_reader" {
  for_each = var.app.kind == "app" ? { for c in var.app.callers : c.object_id => c } : {}

  scope                            = local.key_secret_id
  role_definition_name             = "Key Vault Secrets User"
  principal_id                     = each.key
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
  description                      = "${each.value.name} reads the gateway key of ${var.app.name} (aiplz-gateway-config/stacks/onboarding, ADR-053)."

  depends_on = [azapi_resource_action.key_secret]
}

# ------------------------------------------------------------------ kind foundry-project: the project's connection
# The project's prompt agents call the gateway through this connection (ADR-050): the project's managed identity
# brings the Entra token (authType ProjectManagedIdentity, audience), the key travels as the api-key custom header.
# Created here, not by the landing zone, because the key belongs to the onboarding: one owner per resource, and a PUT
# from another state would drop the key. authType ProjectManagedIdentity and the top-level audience are ahead of the
# published schema (AI Citadel). Foundry echoes customHeaders in responses: nothing is exported.
locals {
  connection_body = var.app.kind == "foundry-project" ? {
    properties = {
      category      = "ApiManagement"
      target        = var.foundry_connection.target
      authType      = "ProjectManagedIdentity"
      audience      = var.foundry_connection.audience
      isSharedToAll = true
      metadata = {
        deploymentInPath    = "true"
        inferenceAPIVersion = var.foundry_connection.inference_api_version
        audience            = var.foundry_connection.audience
        models              = jsonencode([for m in var.app.models : { name = m, properties = { model = { name = m, format = "OpenAI" } } }])
      }
    }
  } : null
}

resource "azapi_resource" "foundry_connection" {
  count = var.app.kind == "foundry-project" ? 1 : 0

  type      = "Microsoft.CognitiveServices/accounts/projects/connections@2025-06-01"
  parent_id = var.foundry_connection.project_id
  name      = var.foundry_connection.name

  schema_validation_enabled = false
  response_export_values    = []

  body = local.connection_body

  # Sent again whenever the key or the rest of the connection changes: a PUT without customHeaders would drop the key.
  sensitive_body = {
    properties = {
      metadata = {
        customHeaders = jsonencode({ (var.gateway_access.key_header) = ephemeral.azapi_resource_action.key.output.primaryKey })
      }
    }
  }
  sensitive_body_version = {
    "properties.metadata.customHeaders" = sha1(jsonencode([local.key_version, local.connection_body]))
  }
}
