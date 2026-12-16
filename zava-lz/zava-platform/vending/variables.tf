variable "environment" {
  type        = string
  description = "Vending environment (platform ADR-0093): canary (develop branch) or prod (main branch). Selects environments/<env>/landing-zones."
  nullable    = false

  validation {
    condition     = contains(["canary", "prod"], var.environment)
    error_message = "environment must be canary or prod."
  }
}

variable "tenant_id" {
  type        = string
  description = "Entra tenant ID of Zava."
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.tenant_id))
    error_message = "tenant_id must be a lower-case GUID."
  }
}

variable "location" {
  type        = string
  description = "Region for landing-zone resources (platform ADR-0022)."
  default     = "eastus2"
  nullable    = false

  validation {
    condition     = contains(["eastus2", "centralus"], var.location)
    error_message = "location must be eastus2 or centralus."
  }
}

variable "landing_zones_path" {
  type        = string
  description = "Folder with one <name>.yaml per landing zone. Null: environments/<environment>/landing-zones (platform ADR-0251)."
  default     = null
}

variable "hub" {
  type = object({
    subscription_name                = optional(string, "sub-platform")
    resource_group_name              = optional(string, "rg-hub-eus2-001")
    virtual_network_name             = optional(string, "vnet-hub-eus2-001")
    firewall_subnet_name             = optional(string, "AzureFirewallSubnet")
    dns_resolver_inbound_subnet_name = optional(string, "snet-hub-dns-in")
    ampls_name                       = optional(string, "ampls-hub-eus2-001")
    firewall_private_ip              = optional(string)
    dns_servers                      = optional(list(string))
  })
  description = <<-EOT
    Hub lookups by deterministic name (platform ADR-0080, ADR-0253). The hub subscription is found by its
    display name (`sub-platform` holds the hub, platform ADR-0120). The firewall IP and the resolver
    inbound IP are the 4th address of their subnets (the first one Azure hands out; platform/ gives the
    resolver that static address), so lookups still work while the lab toggles have the firewall or
    resolver switched off. `firewall_private_ip` / `dns_servers` override the derived values.
  EOT
  default     = {}
  nullable    = false
}

variable "ip_pools" {
  type = object({
    resource_group_name  = optional(string, "rg-hub-eus2-001")
    network_manager_name = optional(string, "vnm-hub-eus2-001")
    pools = optional(map(string), {
      non-prod = "ipam-nonprod-eus2"
      prod     = "ipam-prod-eus2"
    })
  })
  description = "AVNM IPAM pools in the hub subscription (platform ADR-0067); definition files reference the map keys."
  default     = {}
  nullable    = false
}

variable "azure_devops" {
  type = object({
    organization_name = string
    project_name      = optional(string, "zava")
    approvers         = optional(list(string), [])
  })
  description = <<-EOT
    Azure DevOps organization and project (created by bootstrap). `approvers`: user principal names that
    approve prod applies of landing zones — the owner until Platform-Owners takes over (platform ADR-0099).
  EOT
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9-]{0,48}[A-Za-z0-9]$", var.azure_devops.organization_name))
    error_message = "Set azure_devops.organization_name to the Azure DevOps organization (https://dev.azure.com/<name>)."
  }
}

variable "cost_alert_emails" {
  type        = list(string)
  description = "Mailbox(es) where Platform-Owners and FinOps-Readers receive budget and anomaly alerts; subscription Owners are notified too (platform ADR-0062, ADR-0256)."
  nullable    = false

  validation {
    condition     = length(var.cost_alert_emails) > 0 && alltrue([for e in var.cost_alert_emails : can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", e))])
    error_message = "cost_alert_emails needs at least one email address (anomaly alerts only support email)."
  }
}

variable "resource_providers" {
  type        = set(string)
  description = "Resource providers registered in every landing-zone subscription before anything is created (platform ADR-0260). Definitions add workload-specific ones."
  default = [
    "Microsoft.AlertsManagement",
    "Microsoft.Insights",
    "Microsoft.KeyVault",
    "Microsoft.ManagedIdentity",
    "Microsoft.Network",
    "Microsoft.OperationalInsights",
    "Microsoft.PolicyInsights",
    "Microsoft.Security",
    "Microsoft.Storage",
  ]
  nullable = false
}

variable "enable_telemetry" {
  type        = bool
  description = "Azure Verified Modules usage telemetry (sent to Microsoft)."
  default     = true
  nullable    = false
}
