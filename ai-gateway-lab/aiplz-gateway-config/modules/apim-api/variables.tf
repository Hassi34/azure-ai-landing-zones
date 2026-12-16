variable "api_management" {
  description = "The API Management service (found by name in the calling stack)."
  type = object({
    id                  = string
    name                = string
    resource_group_name = string
  })
  nullable = false

  validation {
    condition     = can(regex("^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.ApiManagement/service/[^/]+$", var.api_management.id))
    error_message = "api_management.id must be the ARM ID of an API Management service."
  }
}

variable "api" {
  description = <<-EOT
    The API.
      name          API ID (letters, digits, hyphens)
      display_name  name shown in the portal
      description   what the API is for
      path          URL suffix after the gateway host (no leading or trailing slash)
      openapi_json  OpenAPI 3.0 document (JSON) whose paths become the API's operations: only what it lists is published
      policy_xml    API-scope policy (raw XML, <policies> root)
  EOT
  type = object({
    name         = string
    display_name = string
    description  = string
    path         = string
    openapi_json = string
    policy_xml   = string
  })
  nullable = false

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]{0,79}$", var.api.name))
    error_message = "api.name must be 1-80 lowercase letters, digits or hyphens."
  }
  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9/-]*[a-z0-9]$", var.api.path))
    error_message = "api.path must have no leading or trailing slash."
  }
  validation {
    condition     = try(startswith(jsondecode(var.api.openapi_json).openapi, "3.0."), false)
    error_message = "api.openapi_json must be an OpenAPI 3.0.x JSON document (APIM does not fully support 3.1)."
  }
  validation {
    condition     = strcontains(var.api.policy_xml, "<policies>") && strcontains(var.api.policy_xml, "</policies>")
    error_message = "api.policy_xml must be an API policy document with a <policies> root."
  }
}

variable "app_insights_logger_name" {
  description = "Name of the App Insights logger on the service (created by aiplz-platform/stacks/gateway, brief 5.6)."
  type        = string
  default     = "appi-logger"
  nullable    = false
}

variable "diagnostic" {
  description = <<-EOT
    The API's applicationinsights diagnostic. Bodies are never logged (body_bytes = 0 everywhere): prompts and
    completions may hold PHI in a hospital. metrics_enabled is always on, or llm-emit-token-metric samples are dropped.
      sampling_percentage  share of requests traced (errors are always logged)
      verbosity            verbose | information | error: the lowest trace policy severity sent to App Insights
      request_headers      request headers recorded (never Authorization, never the gateway key)
      response_headers     response headers recorded
  EOT
  type = object({
    sampling_percentage = optional(number, 100)
    verbosity           = optional(string, "information")
    request_headers     = optional(list(string), ["Content-Type", "User-Agent", "x-ms-client-request-id"])
    response_headers    = optional(list(string), ["Content-Type", "Retry-After"])
  })
  default  = {}
  nullable = false

  validation {
    condition     = var.diagnostic.sampling_percentage >= 0 && var.diagnostic.sampling_percentage <= 100
    error_message = "diagnostic.sampling_percentage must be between 0 and 100."
  }
  validation {
    condition     = contains(["verbose", "information", "error"], var.diagnostic.verbosity)
    error_message = "diagnostic.verbosity must be verbose, information or error."
  }
  validation {
    condition     = !contains([for h in concat(var.diagnostic.request_headers, var.diagnostic.response_headers) : lower(h)], "authorization")
    error_message = "The Authorization header must never be logged."
  }
  validation {
    condition     = length(setintersection([for h in concat(var.diagnostic.request_headers, var.diagnostic.response_headers) : lower(h)], [lower(var.subscription_key_name), "ocp-apim-subscription-key"])) == 0
    error_message = "The gateway key header must never be logged (ADR-053)."
  }
}

variable "subscription_key_name" {
  description = "Header and query parameter of the gateway key, the APIM subscription key (aiplz-platform modules/naming gateway_access.key_header, ADR-053): api-key, as AI Citadel's LLM APIs and the Azure OpenAI clients use."
  type        = string
  default     = "api-key"
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z][A-Za-z0-9-]{1,63}$", var.subscription_key_name)) && lower(var.subscription_key_name) != "authorization"
    error_message = "subscription_key_name must be a header name (letters, digits, hyphens), never Authorization."
  }
}

variable "policy_depends_on" {
  description = "IDs of objects the policy references by name (fragments, backends). APIM validates those references when the policy is saved, so the policy waits for them."
  type        = list(string)
  default     = []
  nullable    = false
}
