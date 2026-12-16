# Foundry → AI gateway connection for managed (prompt) agents: "bring your own AI gateway", category
# ApiManagement (ai-platform ADR-0029, ADR-0154). The project's managed identity sends an Entra token for the
# gateway app registration (app role Model.Invoke) and the access contract's subscription key travels as a
# header (ai-platform ADR-0011). The key is ephemeral and only reaches write-only arguments: never in plan or
# state. Agents use the model name `<connection>/<model>`.

locals {
  gateway_enabled = var.ai_gateway != null

  gateway_connection_name = local.gateway_enabled ? var.ai_gateway.connection_name : null
  gateway_companion_name  = local.gateway_enabled ? "${var.ai_gateway.connection_name}-secret-headers" : null
  gateway_secret_header   = local.gateway_enabled ? var.ai_gateway.key_delivery == "secret_header" : false
  gateway_target          = local.gateway_enabled ? "${var.ai_gateway.endpoint}/${trim(var.ai_gateway.llm_api_path, "/")}" : null

  gateway_metadata = local.gateway_enabled ? merge(
    {
      deploymentInPath = tostring(var.ai_gateway.deployment_in_path)
      # Static model list from the access contract (JSON in a string, as the service expects).
      models = jsonencode([for m in var.ai_gateway.models : {
        name = m.name
        properties = {
          model = { name = m.model_name, version = m.model_version, format = m.format }
        }
      }])
    },
    var.ai_gateway.inference_api_version == "" ? {} : { inferenceAPIVersion = var.ai_gateway.inference_api_version },
    # secret_header: the header value lives in the companion connection's credentials (not readable back).
    local.gateway_secret_header ? {
      customHeaders = "{}"
      secretHeaders = jsonencode({ (var.ai_gateway.key_header_name) = { connection = local.gateway_companion_name, key = "header0" } })
    } : {},
  ) : {}
}

# Companion connection that holds the subscription key for `secretHeaders` (Microsoft foundry-samples
# 01-connections/apim-secret-headers). Only in secret_header mode.
resource "azapi_resource" "gateway_key_connection" {
  for_each = local.gateway_secret_header ? var.foundry_projects : {}

  type      = "Microsoft.CognitiveServices/accounts/projects/connections@${local.foundry_api}"
  name      = local.gateway_companion_name
  parent_id = azapi_resource.foundry_project[each.key].id
  locks     = local.foundry_lock
  retry     = local.foundry_retry

  body = {
    properties = {
      category      = "CustomKeys"
      target        = local.gateway_target
      authType      = "CustomKeys"
      isSharedToAll = false
      metadata      = { secretHeadersFor = local.gateway_connection_name }
    }
  }

  sensitive_body = {
    properties = {
      credentials = { keys = { header0 = var.ai_gateway_subscription_key } }
    }
  }
  sensitive_body_version = {
    "properties.credentials.keys.header0" = tostring(var.ai_gateway_subscription_key_version)
  }

  response_export_values = []

  depends_on = [azapi_resource.capability_host]
}

resource "azapi_resource" "gateway_connection" {
  for_each = local.gateway_enabled ? var.foundry_projects : {}

  type      = "Microsoft.CognitiveServices/accounts/projects/connections@${local.foundry_api}"
  name      = local.gateway_connection_name
  parent_id = azapi_resource.foundry_project[each.key].id
  locks     = local.foundry_lock
  retry     = local.foundry_retry

  # The service accepts authType ProjectManagedIdentity, but no published API schema lists it yet
  # (checked against azapi 2.13.0); the forked gateway's access-contract module does the same.
  schema_validation_enabled = false

  body = {
    properties = {
      category      = "ApiManagement"
      target        = local.gateway_target
      authType      = "ProjectManagedIdentity"
      audience      = var.ai_gateway.audience
      isSharedToAll = false
      credentials   = {}
      metadata      = local.gateway_metadata
    }
  }

  # custom_header mode: the key is sent as a custom header (write-only here; the service returns it on read,
  # so nothing from the response is exported).
  sensitive_body = jsondecode(local.gateway_secret_header ? jsonencode({}) : jsonencode({
    properties = {
      metadata = {
        customHeaders = jsonencode({ (var.ai_gateway.key_header_name) = var.ai_gateway_subscription_key })
      }
    }
  }))
  sensitive_body_version = local.gateway_secret_header ? {} : {
    "properties.metadata.customHeaders" = tostring(var.ai_gateway_subscription_key_version)
  }

  response_export_values = []

  depends_on = [azapi_resource.gateway_key_connection]
}
