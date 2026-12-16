variable "tenant_id" {
  type        = string
  description = "Entra tenant ID of Zava."
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.tenant_id))
    error_message = "tenant_id must be a GUID."
  }
}

variable "environments" {
  type        = set(string)
  description = "Environments with gateway and portal app registrations (must match identity/)."
  default     = ["dev", "prod"]
}

variable "gateway_role_assignments" {
  type = map(object({
    environment         = string
    role                = string
    principal_object_id = string
  }))
  description = "Service principals (agent identities, managed identities) granted gateway app roles, keyed by a readable name, e.g. ska-prod-agent."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for a in values(var.gateway_role_assignments) : contains(["Model.Invoke", "MCP.Invoke", "Agent.Invoke"], a.role)])
    error_message = "role must be Model.Invoke, MCP.Invoke or Agent.Invoke."
  }
}

variable "graph_application_readers" {
  type        = set(string)
  description = "Display names of managed identities granted Microsoft Graph Application.Read.All — the AI gateway's vended pipeline identities, whose gateway-config stack reads app-aigw-<env> by name (ai-platform ADR-0101, platform ADR-0121). Add them once vending has created them."
  default     = []
  nullable    = false
}

variable "portal_admin_consent" {
  type        = bool
  description = "Grant tenant-wide admin consent for the agent portal SPA (its own access_as_user scope + openid, profile, offline_access, User.Read)."
  default     = true
  nullable    = false
}
