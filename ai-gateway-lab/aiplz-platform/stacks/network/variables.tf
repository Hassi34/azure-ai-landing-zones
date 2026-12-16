variable "address_space" {
  description = "Hub VNet address space (dev 10.60.0.0/22, prod 10.60.16.0/22; ADR-019)."
  type        = string
  nullable    = false
}

variable "environment_address_block" {
  description = "The environment's /20 (dev 10.60.0.0/20, prod 10.60.16.0/20): every app VNet of the environment lies in it, so nsg-pe lets it reach the gateway."
  type        = string
  nullable    = false

  validation {
    condition     = can(cidrhost(var.environment_address_block, 0)) && try(tonumber(split("/", var.environment_address_block)[1]) == 20, false)
    error_message = "environment_address_block must be a /20."
  }
}

variable "subnet_apim_outbound_cidr" {
  description = "snet-apim-out (dev 10.60.0.0/26, prod 10.60.16.0/26)."
  type        = string
  nullable    = false
}

variable "subnet_private_endpoints_cidr" {
  description = "snet-pe (dev 10.60.0.64/26, prod 10.60.16.64/26). Also the agent template's gateway_subnet_cidr."
  type        = string
  nullable    = false
}

variable "deid_enabled" {
  description = "Run the optional Azure Health Data Services de-identification service (ADR-048): here its ASG and nsg-pe rule 120. Off in the lab; the same value in this environment's ai-services.tfvars and gateway.tfvars."
  type        = bool
  default     = false
  nullable    = false
}

variable "usage_pipeline_enabled" {
  description = "Run the optional per-request usage pipeline (ADR-051): here snet-func, nsg-func, the Event Hubs private endpoint's ASG and rules, and the privatelink.servicebus.windows.net zone. Off in the lab; the same value in this environment's monitoring.tfvars and gateway.tfvars."
  type        = bool
  default     = false
  nullable    = false
}

variable "subnet_functions_cidr" {
  description = "snet-func, used only with usage_pipeline_enabled (dev 10.60.0.128/27, prod 10.60.16.128/27): the usage ledger function's Flex Consumption VNet integration."
  type        = string
  default     = null

  validation {
    condition     = var.subnet_functions_cidr == null || can(cidrhost(coalesce(var.subnet_functions_cidr, "x"), 0))
    error_message = "subnet_functions_cidr must be a CIDR block."
  }

  validation {
    condition     = var.subnet_functions_cidr != null || !var.usage_pipeline_enabled
    error_message = "usage_pipeline_enabled needs subnet_functions_cidr (snet-func)."
  }
}

variable "gateway_config_principal_id" {
  description = "Object ID of id-aiplz-gwcfg-apply-<env> (pipeline: GWCFG_APPLY_PRINCIPAL_ID): Network Contributor on the hub VNet (peerings) and Private DNS Zone Contributor on privatelink.azure-api.net (landing zone VNet links) and privatelink.vaultcore.azure.net (the link and each workload Key Vault's record, ADR-053)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.gateway_config_principal_id))
    error_message = "gateway_config_principal_id must be a GUID (an object ID)."
  }
}
