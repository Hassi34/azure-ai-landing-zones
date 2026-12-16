variable "apim_sku_name" {
  description = "APIM SKU and units (ADR-005: StandardV2_1 in both environments)."
  type        = string
  default     = "StandardV2_1"
  nullable    = false
}

variable "apim_publisher_name" {
  description = "Publisher name APIM shows."
  type        = string
  nullable    = false
}

variable "apim_publisher_email" {
  description = "Publisher e-mail APIM requires: a role mailbox, never a person."
  type        = string
  nullable    = false
}

variable "apim_public_network_access_enabled" {
  description = "Wanted public access of the gateway (ADR-035): false. The first apply still creates it open; the next closes it."
  type        = bool
  default     = false
  nullable    = false
}

variable "foundry_agents_enabled" {
  description = "Foundry prompt agents use this gateway (ADR-050): public network access stays on after pass 2 (the private endpoint stays too), so Microsoft's managed agent inference plane can reach aiplz-gateway-config's /foundry/openai entrance. The same value as foundry_agents_enabled in aiplz-gateway-config environments/<env>. false = a private-only gateway, closed by pass 2 (ADR-035)."
  type        = bool
  default     = false
  nullable    = false
}

variable "gateway_config_principal_id" {
  description = "Object ID of id-aiplz-gwcfg-apply-<env> (pipeline: GWCFG_APPLY_PRINCIPAL_ID): API Management Service Contributor on the gateway."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.gateway_config_principal_id))
    error_message = "gateway_config_principal_id must be a GUID (an object ID)."
  }
}

variable "deid_enabled" {
  description = "The optional de-identification service exists (ai-services deid_enabled, ADR-048): the gateway identity gets DeID Realtime Data User on it. The same value in this environment's network.tfvars and ai-services.tfvars."
  type        = bool
  default     = false
  nullable    = false
}

variable "usage_pipeline_enabled" {
  description = "The optional per-request usage pipeline exists (monitoring usage_pipeline_enabled, ADR-051): the gateway gets the Event Hubs logger usage-eventhub-logger and its identity Azure Event Hubs Data Sender on the event hub. The same value in this environment's network.tfvars and monitoring.tfvars, and in aiplz-gateway-config's environments/<env>."
  type        = bool
  default     = false
  nullable    = false
}

variable "purge_soft_deleted_on_destroy" {
  description = "Purge the APIM service when lab-down destroys it (needs a subscription-scoped purge right; off by default, then lab-up recovers it)."
  type        = bool
  default     = false
  nullable    = false
}
