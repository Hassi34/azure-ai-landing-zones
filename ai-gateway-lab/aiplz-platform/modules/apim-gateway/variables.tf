variable "name" {
  description = "Name of the API Management service (modules/naming: platform.apim; globally unique)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-zA-Z][a-zA-Z0-9-]{0,48}[a-zA-Z0-9]$", var.name))
    error_message = "name must be 2-50 letters, digits or hyphens, starting with a letter."
  }
}

variable "resource_group_name" {
  description = "Existing gateway resource group (created by bootstrap)."
  type        = string
  nullable    = false
}

variable "location" {
  description = "Azure region; the integration VNet must be in the same region (Microsoft)."
  type        = string
  nullable    = false
}

variable "subscription_id" {
  description = "Subscription of the service: the existence probe reads /subscriptions/<id>/resourceGroups/<rg>/providers/Microsoft.ApiManagement/service/<name>."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "subscription_id must be a GUID."
  }
}

variable "sku_name" {
  description = "Standard v2 with N units: StandardV2_1 in the lab (ADR-005). Only Standard v2 is supported by this module (private endpoint in, VNet integration out)."
  type        = string
  default     = "StandardV2_1"
  nullable    = false

  validation {
    condition     = can(regex("^StandardV2_([1-9]|10)$", var.sku_name))
    error_message = "sku_name must be StandardV2_<1-10>."
  }
}

variable "publisher_name" {
  description = "Publisher name shown by APIM."
  type        = string
  nullable    = false
}

variable "publisher_email" {
  description = "Publisher e-mail APIM requires: a role mailbox, not a person (no notifications are configured)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[^@\\s]+@[^@\\s]+\\.[a-z]{2,}$", var.publisher_email))
    error_message = "publisher_email must be an e-mail address."
  }
}

variable "outbound_subnet_id" {
  description = "snet-apim-out: the subnet for outbound VNet integration (delegated Microsoft.Web/serverFarms, dedicated to this instance)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[0-9a-f-]{36}/resourceGroups/[^/]+/providers/Microsoft\\.Network/virtualNetworks/[^/]+/subnets/[^/]+$", var.outbound_subnet_id))
    error_message = "outbound_subnet_id must be a subnet resource ID."
  }
}

variable "private_endpoint" {
  description = "The gateway's inbound private endpoint (subresource Gateway) in the hub's snet-pe, its DNS zone (privatelink.azure-api.net) and the ASG nsg-pe rule 100 targets."
  type = object({
    name                          = string
    subnet_id                     = string
    private_dns_zone_id           = string
    application_security_group_id = string
  })
  nullable = false

  validation {
    condition     = endswith(lower(var.private_endpoint.private_dns_zone_id), "/providers/microsoft.network/privatednszones/privatelink.azure-api.net")
    error_message = "private_endpoint.private_dns_zone_id must be the privatelink.azure-api.net zone."
  }

  validation {
    condition     = can(regex("(?i)^/subscriptions/[0-9a-f-]{36}/resourceGroups/[^/]+/providers/Microsoft\\.Network/virtualNetworks/[^/]+/subnets/[^/]+$", var.private_endpoint.subnet_id))
    error_message = "private_endpoint.subnet_id must be a subnet resource ID."
  }
}

variable "public_network_access_enabled" {
  description = <<-EOT
    The wanted public access of the gateway once it exists (ADR-035). Azure refuses to create a v2 service closed, so
    the first apply always creates it open; the next apply of the same configuration sets this value. true for a gateway
    with a public entrance (Foundry prompt agents, ADR-050): the private endpoint stays either way.
  EOT
  type        = bool
  default     = false
  nullable    = false
}

variable "application_insights_id" {
  description = "App Insights component the logger writes to."
  type        = string
  nullable    = false
}

variable "application_insights_connection_string" {
  description = "Connection string of App Insights (an identifier; with local auth off it cannot send telemetry on its own)."
  type        = string
  sensitive   = true
  nullable    = false
}

variable "log_analytics_workspace_id" {
  description = "Workspace for the service's diagnostic setting (gateway logs, no bodies)."
  type        = string
  nullable    = false
}

variable "logger_name" {
  description = "Name of the App Insights logger: a contract with aiplz-gateway-config (brief §5.6)."
  type        = string
  default     = "appi-logger"
  nullable    = false
}

variable "named_values" {
  description = "Values of the four aiplz-* named values gateway-config's policies read (brief §5.6)."
  type = object({
    environment           = string
    tenant_id             = string
    gateway_app_client_id = string
    gateway_audience      = string
  })
  nullable = false

  validation {
    condition     = contains(["dev", "prod"], var.named_values.environment)
    error_message = "named_values.environment must be dev or prod."
  }

  validation {
    condition = alltrue([for v in [var.named_values.tenant_id, var.named_values.gateway_app_client_id] :
    can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", v))])
    error_message = "named_values.tenant_id and named_values.gateway_app_client_id must be GUIDs."
  }

  validation {
    condition     = startswith(var.named_values.gateway_audience, "api://")
    error_message = "named_values.gateway_audience must be an api:// identifier URI."
  }
}

variable "foundry_account_id" {
  description = "Foundry account the gateway identity may call (Cognitive Services OpenAI User + Cognitive Services User)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[0-9a-f-]{36}/resourceGroups/[^/]+/providers/Microsoft\\.CognitiveServices/accounts/[^/]+$", var.foundry_account_id))
    error_message = "foundry_account_id must be a Cognitive Services account resource ID."
  }
}

variable "deid_service_id" {
  description = "The optional de-identification service (ADR-048): the gateway identity gets DeID Realtime Data User on it. null = the service is off."
  type        = string
  default     = null

  validation {
    condition     = var.deid_service_id == null || can(regex("(?i)^/subscriptions/[0-9a-f-]{36}/resourceGroups/[^/]+/providers/Microsoft\\.HealthDataAIServices/deidServices/[^/]+$", coalesce(var.deid_service_id, "x")))
    error_message = "deid_service_id must be a Microsoft.HealthDataAIServices/deidServices resource ID."
  }
}

variable "usage_event_hub" {
  description = "The optional usage pipeline's event hub (ADR-051): the gateway identity gets Azure Event Hubs Data Sender on it and the logger usage_logger_name writes to it. namespace_host is <namespace>.servicebus.windows.net. null = the pipeline is off."
  type = object({
    id             = string
    name           = string
    namespace_host = string
  })
  default = null

  validation {
    condition = var.usage_event_hub == null || try(
      can(regex("(?i)^/subscriptions/[0-9a-f-]{36}/resourceGroups/[^/]+/providers/Microsoft\\.EventHub/namespaces/[^/]+/eventhubs/[^/]+$", var.usage_event_hub.id)) &&
      endswith(var.usage_event_hub.namespace_host, ".servicebus.windows.net") && !startswith(var.usage_event_hub.namespace_host, "https://"),
    false)
    error_message = "usage_event_hub.id must be an event hub resource ID and namespace_host <namespace>.servicebus.windows.net (no scheme)."
  }
}

variable "usage_logger_name" {
  description = "Name of the usage pipeline's logger: a contract with aiplz-gateway-config's usage event fragment (modules/naming: platform.usage_pipeline.apim_logger)."
  type        = string
  default     = "usage-eventhub-logger"
  nullable    = false
}

variable "gateway_config_principal_id" {
  description = "Object ID of id-aiplz-gwcfg-apply-<env>: API Management Service Contributor on the service. null = no assignment (local experiments only)."
  type        = string
  default     = null

  validation {
    condition     = var.gateway_config_principal_id == null || can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", coalesce(var.gateway_config_principal_id, "x")))
    error_message = "gateway_config_principal_id must be a GUID."
  }
}

variable "tags" {
  description = "Tags for every resource."
  type        = map(string)
  default     = {}
  nullable    = false
}
