variable "environment" {
  type        = string
  description = "Portal environment: dev or prod, each in its own resource group of sub-portal (portal ADR-0008)."
  nullable    = false

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "location" {
  type        = string
  description = "Region of the portal (platform ADR-0022)."
  default     = "eastus2"
  nullable    = false

  validation {
    condition     = var.location == "eastus2"
    error_message = "The portal runs in eastus2 (the spoke, the gateway and Static Web Apps are there)."
  }
}

variable "tags" {
  type = object({
    owner               = optional(string, "AI-Platform-Ops")
    cost_center         = optional(string, "ai-platform")
    application         = optional(string, "agent-portal")
    data_classification = optional(string, "PHI") # conversations may contain PHI (platform ADR-0004)
    criticality         = optional(string, "Tier2")
    compliance_scope    = optional(string, "HIPAA")
  })
  description = "Healthcare tag values (platform ADR-0021); defaults match vending's portal definition. Environment and ManagedBy are set here."
  default     = {}
  nullable    = false
}

variable "backend" {
  type = object({
    image               = optional(string, "mcr.microsoft.com/azuredocs/containerapps-helloworld:latest")
    cpu                 = optional(number, 0.25)
    memory              = optional(string, "0.5Gi")
    min_replicas        = optional(number, 0)
    max_replicas        = optional(number, 2)
    concurrent_requests = optional(number, 20)
  })
  description = <<-EOT
    Backend container app (portal ADR-0108). `image` is only the first revision's placeholder: the app
    pipeline deploys the real image (`az containerapp update`) and Terraform ignores image changes.
    Smallest Consumption size (0.25 vCPU, 0.5 GiB), scale to zero, at most two replicas.
  EOT
  default     = {}
  nullable    = false

  validation {
    condition     = var.backend.min_replicas >= 0 && var.backend.max_replicas >= max(1, var.backend.min_replicas) && var.backend.max_replicas <= 10
    error_message = "backend replicas: 0 <= min_replicas <= max_replicas <= 10, max_replicas >= 1."
  }
}

variable "gateway" {
  type = object({
    subscription_id   = optional(string)
    subscription_name = optional(string)
    key_secret_name   = optional(string, "PORTAL-AGENT-KEY")
  })
  description = <<-EOT
    The AI gateway of the same environment (portal ADR-0111). Its subscription is found by display name
    (sub-aigw-<env>) unless `subscription_id` is set; APIM, API Center and Key Vault names follow from the
    shared naming module. `key_secret_name` is the Key Vault secret holding the portal-backend contract key
    (zava-ai-gateway-config/<env>/access-contracts/portal-backend.tfvars).
  EOT
  default     = {}
  nullable    = false
}

variable "agent_catalogue" {
  type = object({
    api_kinds = optional(list(string), ["a2a"])
    workspace = optional(string, "default")
  })
  description = "API Center APIs the backend lists as agents (portal ADR-0103): their kind(s) and the API Center workspace."
  default     = {}
  nullable    = false

  validation {
    condition     = length(var.agent_catalogue.api_kinds) > 0 && alltrue([for k in var.agent_catalogue.api_kinds : can(regex("^[A-Za-z0-9-]+$", k))])
    error_message = "agent_catalogue.api_kinds: at least one kind, letters, digits and hyphens only."
  }
}

variable "entra" {
  type = object({
    portal_client_id  = optional(string)
    gateway_client_id = optional(string)
  })
  description = "Client IDs of app-portal-<env> and app-aigw-<env>. Null: looked up by display name (needs Graph Application.Read.All)."
  default     = {}
  nullable    = false

  validation {
    condition = alltrue([
      for id in [var.entra.portal_client_id, var.entra.gateway_client_id] :
      id == null || can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", coalesce(id, "x")))
    ])
    error_message = "entra client IDs must be GUIDs."
  }
}

variable "monitoring" {
  type = object({
    ampls_enabled              = optional(bool, true)
    platform_subscription_id   = optional(string)
    platform_subscription_name = optional(string, "sub-platform")
    daily_data_cap_in_gb       = optional(number, 0.5)
    internet_ingestion_enabled = optional(bool, false)
  })
  description = <<-EOT
    Application Insights (portal ADR-0110): bound to the gateway's AI trace workspace and joined to the hub
    AMPLS `ampls-hub-eus2-001` in sub-platform (found by display name unless an ID is given). Without the
    AMPLS, internet ingestion must be on or the backend's telemetry can't arrive.
  EOT
  default     = {}
  nullable    = false

  validation {
    condition     = var.monitoring.ampls_enabled || var.monitoring.internet_ingestion_enabled
    error_message = "With ampls_enabled = false, set internet_ingestion_enabled = true."
  }
}

variable "subnet_address_prefixes" {
  type = object({
    container_apps    = optional(string)
    private_endpoints = optional(string)
  })
  description = "Subnet ranges. Null: derived from the vended /22 spoke — Container Apps the first /24, private endpoints the /26 after it (platform ADR-0082, portal ADR-0117)."
  default     = {}
  nullable    = false
}

variable "enable_telemetry" {
  type        = bool
  description = "Azure Verified Modules usage telemetry (inside modules/subnet-baseline)."
  default     = false
  nullable    = false
}
