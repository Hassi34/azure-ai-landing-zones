variable "tenant_id" {
  type        = string
  description = "Entra tenant ID of Zava."
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.tenant_id))
    error_message = "tenant_id must be a GUID."
  }
}

variable "group_members" {
  type        = map(set(string))
  description = "Members per persona group, by user principal name (platform ADR-0106). Keep real UPNs in the gitignored tfvars."
  default     = {}
  nullable    = false

  validation {
    condition = alltrue([for g in keys(var.group_members) : contains([
      "Platform-Owners", "Platform-Contributors", "Network-Ops", "Security-Ops", "AI-Platform-Ops",
      "App-ska-Owners", "App-ska-Devs", "FinOps-Readers", "Auditors", "Agent-Portal-Users",
    ], g)])
    error_message = "group_members keys must be persona group names (see locals.tf)."
  }
}

variable "environments" {
  type        = set(string)
  description = "Environments that get an AI gateway and an agent portal app registration (platform ADR-0108, ADR-0109)."
  default     = ["dev", "prod"]

  validation {
    condition     = alltrue([for e in var.environments : contains(["dev", "prod"], e)])
    error_message = "environments may only contain dev and prod."
  }
}

variable "portal_redirect_uris" {
  type        = map(list(string))
  description = "SPA redirect URIs of the agent portal per environment; added by PR once the Static Web Apps exist."
  default     = {}
  nullable    = false

  validation {
    condition = alltrue(flatten([
      for env, uris in var.portal_redirect_uris : [for u in uris : startswith(u, "https://") || startswith(u, "http://localhost")]
    ]))
    error_message = "Redirect URIs must use https:// (or http://localhost for local development)."
  }
}

variable "portal_backend_identities" {
  type = map(object({
    principal_id = string
  }))
  description = "Managed identity (object/principal ID) of the portal backend per environment; trusted through a federated credential so the backend needs no secret. Added by PR once the backend exists."
  default     = {}
  nullable    = false
}
