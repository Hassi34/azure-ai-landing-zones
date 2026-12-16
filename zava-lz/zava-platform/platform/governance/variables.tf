# --- Common platform variables (../environments/<env>/platform.tfvars) -----------------------------

variable "environment" {
  type        = string
  description = "Platform environment: prod (the zava tree) or canary (the zava-canary tree) — platform ADR-0068, ADR-0093."
  nullable    = false

  validation {
    condition     = contains(["prod", "canary"], var.environment)
    error_message = "environment must be prod or canary."
  }
}

variable "location" {
  type        = string
  description = "Primary region (platform ADR-0022). Policy assignments and DINE deployments use it."
  default     = "eastus2"
}

variable "subscription_ids" {
  type = object({
    platform = string # sub-platform: management, connectivity and identity together (platform ADR-0120)
  })
  description = "Platform subscription (ALZ single-platform-subscription pattern, platform ADR-0120). Canary uses the same ID only to point policy parameters at the shared workspace and DNS zones; sub-canary is placed by vending."
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.subscription_ids.platform))
    error_message = "subscription_ids.platform must be a lower-case GUID — fill in platform/environments/<env>/platform.tfvars."
  }
}

# --- Governance -------------------------------------------------------------------------------------

variable "policy_enforcement_mode" {
  type        = string
  description = "Rollout switch (platform ADR-0030, ADR-0203). DoNotEnforce: every assignment in the tree is audit-only. Default: library enforcement modes return and the ai-platform / corp-phi guardrails are enforced."
  default     = "DoNotEnforce"

  validation {
    condition     = contains(["DoNotEnforce", "Default"], var.policy_enforcement_mode)
    error_message = "policy_enforcement_mode must be DoNotEnforce or Default."
  }
}

variable "subscription_placement_enabled" {
  type        = bool
  description = "Place sub-platform into zava-platform. Prod only; sub-canary is placed by vending."
  default     = false
}

variable "hierarchy_settings" {
  type = object({
    default_management_group_key             = string
    require_authorization_for_group_creation = optional(bool, true)
  })
  description = "Tenant-wide management group settings (prod only, platform ADR-0208): where new subscriptions land and whether creating management groups needs authorization. Null leaves the tenant as it is."
  default     = null
}

variable "alert_email_addresses" {
  type        = list(string)
  description = "Mailboxes for service health alerts (ALZ Deploy-SvcHealth-BuiltIn). No personal addresses — use a shared mailbox or distribution list."
  default     = []
}

variable "security_contact_email" {
  type        = string
  description = "Defender for Cloud security contact (ALZ Deploy-MDFC-Config)."
  default     = "security_contact@replace_me"
}

variable "tag_policy_excluded_resource_group_patterns" {
  type        = list(string)
  description = "Resource groups the healthcare tag policies skip: created by Azure services or by DeployIfNotExists policies without tags. The service health and Defender export groups are added automatically."
  default     = ["NetworkWatcherRG", "DefaultResourceGroup-*", "ME_*", "MC_*", "AzureBackupRG*"]
}

variable "tag_policy_require_effect" {
  type        = string
  description = "Effect of the required-tag rules on subscriptions and resource groups (platform ADR-0021)."
  default     = "Deny"

  validation {
    condition     = contains(["Deny", "Audit", "Disabled"], var.tag_policy_require_effect)
    error_message = "tag_policy_require_effect must be Deny, Audit or Disabled."
  }
}

variable "persona_group_object_ids" {
  type        = map(string)
  description = "Object IDs of the persona groups created by identity/ (keyed by group name). Platform has no Graph rights, so IDs are tfvars (platform ADR-0080). Missing groups are skipped."
  default     = {}
}

variable "persona_role_assignments" {
  type = map(object({
    group            = string
    role             = string # built-in role name, or alz:<ALZ custom role> (Network-Management, Security-Operations, ...)
    management_group = string # logical key: root, platform, ai_platform, landingzones, corp, corp_phi, online, ...
  }))
  description = "Standing group roles at management group scope (platform ADR-0052, ADR-0053, ADR-0207). Applied to the environment's own tree."
  default = {
    platform-owners       = { group = "Platform-Owners", role = "Owner", management_group = "root" }
    platform-contributors = { group = "Platform-Contributors", role = "Contributor", management_group = "platform" }
    network-ops-network   = { group = "Network-Ops", role = "alz:Network-Management", management_group = "platform" }
    network-ops-reader    = { group = "Network-Ops", role = "Reader", management_group = "root" }
    security-ops          = { group = "Security-Ops", role = "alz:Security-Operations", management_group = "root" }
    ai-platform-ops       = { group = "AI-Platform-Ops", role = "Contributor", management_group = "ai_platform" }
    finops-readers        = { group = "FinOps-Readers", role = "Cost Management Reader", management_group = "root" }
    auditors              = { group = "Auditors", role = "Reader", management_group = "root" }
  }
}

variable "vending_rights_enabled" {
  type        = bool
  description = "Grant vending's apply identity its landing-zone owner role (platform ADR-0103). Needs bootstrap's vending identities to exist."
  default     = true
}

variable "policy_exemptions" {
  type = map(object({
    scope                           = string # resource, resource group, subscription or management group ID
    management_group_key            = string # where the exempted assignment lives (logical key)
    policy_assignment_name          = string
    policy_definition_reference_ids = optional(list(string), [])
    category                        = string # Waiver or Mitigated
    description                     = string
    owner                           = string
    expires_on                      = optional(string) # RFC 3339; required for Waiver (platform ADR-0075)
  }))
  description = "Narrow policy exemptions as code, proposed by the consuming layer by PR (platform ADR-0032, ADR-0075)."
  default     = {}

  validation {
    condition     = alltrue([for e in values(var.policy_exemptions) : contains(["Waiver", "Mitigated"], e.category)])
    error_message = "Exemption category must be Waiver or Mitigated."
  }

  validation {
    condition     = alltrue([for e in values(var.policy_exemptions) : e.category != "Waiver" || can(formatdate("YYYY", e.expires_on))])
    error_message = "Waiver exemptions need an RFC 3339 expires_on (time-boxed, 90 days — platform ADR-0075)."
  }
}

variable "enable_telemetry" {
  type        = bool
  description = "Azure Verified Modules usage telemetry (sent to Microsoft)."
  default     = true
}
