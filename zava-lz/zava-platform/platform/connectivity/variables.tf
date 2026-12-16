# --- Common platform variables (../environments/<env>/platform.tfvars) -----------------------------

variable "environment" {
  type        = string
  description = "Platform environment. The hub exists once and serves both trees (platform ADR-0202), so only prod is valid."
  nullable    = false

  validation {
    condition     = var.environment == "prod"
    error_message = "The connectivity root is deployed in prod only; canary spokes peer to the shared hub (platform ADR-0202)."
  }
}

variable "location" {
  type        = string
  description = "Primary region (platform ADR-0022)."
  default     = "eastus2"
}

variable "subscription_ids" {
  type = object({
    platform = string # sub-platform: management, connectivity and identity together (platform ADR-0120)
  })
  description = "Platform subscription (ALZ single-platform-subscription pattern, platform ADR-0120)."
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.subscription_ids.platform))
    error_message = "subscription_ids.platform must be a lower-case GUID — fill in platform/environments/<env>/platform.tfvars."
  }
}

# --- Lab toggles (platform ADR-0006, ADR-0059) -------------------------------------------------------

variable "enable_firewall" {
  type        = bool
  description = "Azure Firewall Basic + policy + rule collection groups (platform ADR-0036). Off = no spoke egress."
  default     = true
}

variable "enable_bastion" {
  type        = bool
  description = "Azure Bastion Basic (platform ADR-0070)."
  default     = false
}

variable "enable_jumpbox" {
  type        = bool
  description = "Windows jumpbox (platform ADR-0070, ADR-0084). Useful only with Bastion and the firewall on."
  default     = false
}

variable "enable_dns_resolver" {
  type        = bool
  description = "DNS Private Resolver inbound endpoint (platform ADR-0039). Off = spokes can't resolve private zones."
  default     = true
}

# --- Network ------------------------------------------------------------------------------------------

variable "hubs" {
  type = map(object({
    enabled              = bool
    location             = string
    address_space        = string # the hub /22
    region_address_space = string # the region /16, routed through the hub
  }))
  description = "Hub per region (platform ADR-0022, ADR-0035, ADR-0084). The primary (key `primary`) is East US 2; Central US is designed and off."
  default = {
    primary = {
      enabled              = true
      location             = "eastus2"
      address_space        = "10.100.0.0/22"
      region_address_space = "10.100.0.0/16"
    }
    secondary = {
      enabled              = false
      location             = "centralus"
      address_space        = "10.101.0.0/22"
      region_address_space = "10.101.0.0/16"
    }
  }

  validation {
    condition     = try(var.hubs.primary.enabled, false)
    error_message = "A hub keyed `primary` must exist and be enabled."
  }

  validation {
    condition     = alltrue([for h in values(var.hubs) : endswith(h.address_space, "/22") && can(cidrhost(h.region_address_space, 0))])
    error_message = "Hubs are /22 inside their region's address space (platform ADR-0035)."
  }
}

variable "ip_pools" {
  type = object({
    region   = optional(string, "10.100.0.0/16")
    platform = optional(string, "10.100.0.0/20")
    nonprod  = optional(string, "10.100.64.0/18")
    prod     = optional(string, "10.100.128.0/18")
    static_reservations = optional(map(string), {
      hub    = "10.100.0.0/22"
      devops = "10.100.4.0/22"
    })
  })
  description = "AVNM IPAM pools of the primary region (platform ADR-0067, ADR-0096)."
  default     = {}
}

variable "avnm_scope_management_groups" {
  type        = list(string)
  description = "Management groups the network manager (and its IP pools) serves: the production and canary trees (platform ADR-0067, ADR-0202)."
  default     = ["zava", "zava-canary"]
}

variable "register_network_provider_on_management_groups" {
  type        = bool
  description = "Register Microsoft.Network at the AVNM scope management groups (AVNM requirement). Needs Microsoft.Network/register/action there, which bootstrap's management group contributor role lacks — or run `az provider register --namespace Microsoft.Network -m <mg>` once (platform ADR-0214)."
  default     = false
}

variable "ampls_access_modes" {
  type = object({
    ingestion = optional(string, "Open")
    query     = optional(string, "Open")
  })
  description = "Hub AMPLS access modes: ingestion Open until every resource has joined, then PrivateOnly; query stays Open (platform ADR-0071)."
  default     = {}

  validation {
    condition     = alltrue([for m in [var.ampls_access_modes.ingestion, var.ampls_access_modes.query] : contains(["Open", "PrivateOnly"], m)])
    error_message = "Access modes are Open or PrivateOnly."
  }
}

variable "firewall_rules_path" {
  type        = string
  description = "Folder with one YAML file per rule collection group (platform ADR-0038, ADR-0213). Relative to this root."
  default     = "firewall-rules"
}

# --- Jumpbox --------------------------------------------------------------------------------------------

variable "jumpbox" {
  type = object({
    size             = optional(string, "Standard_B2s")
    image_sku        = optional(string, "2022-datacenter-azure-edition-smalldisk")
    shutdown_time    = optional(string, "1900")
    shutdown_zone    = optional(string, "Eastern Standard Time")
    admin_group_keys = optional(list(string), ["Platform-Owners", "Network-Ops"])
  })
  description = "Jumpbox sizing and auto-shutdown (platform ADR-0070, ADR-0084)."
  default     = {}
}

variable "persona_group_object_ids" {
  type        = map(string)
  description = "Object IDs of persona groups (from identity/), for Entra sign-in to the jumpbox. Missing groups are skipped."
  default     = {}
}

# --- Rights for other layers ------------------------------------------------------------------------

variable "vending_environments" {
  type = map(object({
    pools = list(string) # IP pools the environment's spokes come from
  }))
  description = "Vending environments whose apply identity gets hub peering, IP pool and AVNM read rights (platform ADR-0103)."
  default = {
    prod   = { pools = ["nonprod", "prod"] }
    canary = { pools = ["nonprod"] }
  }
}

variable "dns_policy_assignments" {
  type = map(object({
    management_group = string
    assignment_name  = string
  }))
  description = "DNS DeployIfNotExists assignments (from ../governance) whose identities may write into the central zones (platform ADR-0205)."
  default = {
    lz-alz         = { management_group = "zava-landingzones", assignment_name = "Deploy-Private-DNS-Zones" }
    lz-aic         = { management_group = "zava-landingzones", assignment_name = "Deploy-AIC-Pvt-DNS" }
    aip-alz        = { management_group = "zava-ai-platform", assignment_name = "Deploy-Private-DNS-Zones" }
    aip-aic        = { management_group = "zava-ai-platform", assignment_name = "Deploy-AIC-Pvt-DNS" }
    canary-lz-alz  = { management_group = "zava-landingzones-canary", assignment_name = "Deploy-Private-DNS-Zones" }
    canary-lz-aic  = { management_group = "zava-landingzones-canary", assignment_name = "Deploy-AIC-Pvt-DNS" }
    canary-aip-alz = { management_group = "zava-ai-platform-canary", assignment_name = "Deploy-Private-DNS-Zones" }
    canary-aip-aic = { management_group = "zava-ai-platform-canary", assignment_name = "Deploy-AIC-Pvt-DNS" }
  }
}

variable "enable_telemetry" {
  type        = bool
  description = "Azure Verified Modules usage telemetry (sent to Microsoft)."
  default     = true
}
