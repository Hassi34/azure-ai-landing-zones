variable "display_name" {
  description = "Display name of the app registration (modules/naming: platform.gateway_entra_app, app-aigw-<env>)."
  type        = string
  nullable    = false

  validation {
    condition     = length(var.display_name) >= 3 && length(var.display_name) <= 120
    error_message = "display_name must be 3-120 characters."
  }
}

variable "identifier_uri" {
  description = "Application ID URI (modules/naming: platform.gateway_audience, api://app-aigw-<env>). Callers ask for <uri>/.default; other stacks find the app by it."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^api://[a-z0-9][a-z0-9-]{1,62}$", var.identifier_uri))
    error_message = "identifier_uri must look like api://app-aigw-<env>."
  }
}

variable "owners" {
  description = "Additional owner object IDs (users or service principals). The identity running Terraform is always an owner: Application.ReadWrite.OwnedBy needs that."
  type        = set(string)
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for o in var.owners : can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", o))])
    error_message = "owners must be object IDs (GUIDs)."
  }
}

variable "invoke_role_value" {
  description = "Value of the app role defined for production use (callers granted it through access packages). The lab authorises callers by object ID in the gateway instead (ADR-008), so no policy requires it yet."
  type        = string
  default     = "Gateway.Invoke"
  nullable    = false
}
