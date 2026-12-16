variable "api_management_id" {
  description = "Resource ID of the API Management service."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.ApiManagement/service/[^/]+$", var.api_management_id))
    error_message = "api_management_id must be the ARM ID of an API Management service."
  }
}

variable "name" {
  description = "Backend ID, the name policies use in set-backend-service and llm-content-safety backend-id."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9-]{1,80}$", var.name))
    error_message = "name must be 1-80 letters, digits or hyphens."
  }
}

variable "description" {
  description = "Description shown in the portal."
  type        = string
  nullable    = false
}

variable "url" {
  description = "Backend runtime URL. HTTPS only (for example https://<account>.cognitiveservices.azure.com/openai)."
  type        = string
  nullable    = false

  validation {
    condition     = startswith(var.url, "https://") && !endswith(var.url, "/")
    error_message = "url must start with https:// and have no trailing slash."
  }
}

variable "managed_identity" {
  description = <<-EOT
    Managed identity credentials APIM uses to call the backend (keyless).
      resource   token audience, for Foundry and Content Safety https://cognitiveservices.azure.com
      client_id  client ID of a user-assigned identity of APIM; null = APIM's system-assigned identity
  EOT
  type = object({
    resource  = string
    client_id = optional(string)
  })
  nullable = false

  validation {
    condition     = startswith(var.managed_identity.resource, "https://")
    error_message = "managed_identity.resource must be an https audience."
  }
  validation {
    condition     = var.managed_identity.client_id == null || can(regex("^[0-9a-f]{8}-([0-9a-f]{4}-){3}[0-9a-f]{12}$", coalesce(var.managed_identity.client_id, "x")))
    error_message = "managed_identity.client_id must be a lowercase GUID or null."
  }
}

variable "circuit_breaker" {
  description = <<-EOT
    One circuit breaker rule (APIM allows one per backend). Null = no breaker. Defaults follow AI Citadel's
    Foundry backends: trip for one minute after 3 failures (429, 500-503) in 5 minutes, honouring Retry-After.
  EOT
  type = object({
    failure_count      = optional(number, 3)
    failure_interval   = optional(string, "PT5M")
    trip_duration      = optional(string, "PT1M")
    accept_retry_after = optional(bool, true)
    error_reasons      = optional(list(string), ["Server errors"])
    status_code_ranges = optional(list(object({ min = number, max = number })), [{ min = 429, max = 429 }, { min = 500, max = 503 }])
  })
  default = null

  validation {
    condition     = var.circuit_breaker == null || try(var.circuit_breaker.failure_count >= 1, false)
    error_message = "circuit_breaker.failure_count must be at least 1."
  }
  validation {
    condition = var.circuit_breaker == null || alltrue([
      for d in(var.circuit_breaker == null ? [] : [var.circuit_breaker.failure_interval, var.circuit_breaker.trip_duration]) :
      can(regex("^PT[0-9]+[SMH]$", d))
    ])
    error_message = "circuit_breaker.failure_interval and trip_duration must be ISO 8601 durations such as PT30S, PT5M or PT1H."
  }
  validation {
    condition = var.circuit_breaker == null || alltrue([
      for r in(var.circuit_breaker == null ? [] : var.circuit_breaker.status_code_ranges) : r.min >= 100 && r.max <= 599 && r.min <= r.max
    ])
    error_message = "circuit_breaker.status_code_ranges must be HTTP status ranges with min <= max."
  }
}
