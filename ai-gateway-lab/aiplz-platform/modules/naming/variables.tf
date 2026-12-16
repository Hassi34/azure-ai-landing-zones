variable "subscription_id" {
  description = "Subscription the lab runs in. The global-name suffix is derived from it unless `suffix` is set."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "subscription_id must be a GUID."
  }
}

variable "suffix" {
  description = "Override of the derived suffix (5 lowercase hex characters by default). Use only to move off a name held by a soft-deleted resource."
  type        = string
  default     = null

  validation {
    condition     = var.suffix == null || can(regex("^[a-z0-9]{4,6}$", var.suffix))
    error_message = "suffix must be 4-6 lowercase letters or digits."
  }
}

variable "environment" {
  description = "dev or prod. Null returns only the shared names (bootstrap, governance)."
  type        = string
  default     = null

  validation {
    condition     = var.environment == null || contains(["dev", "prod"], coalesce(var.environment, "x"))
    error_message = "environment must be dev or prod."
  }
}

variable "location" {
  description = "Azure region (programmatic name)."
  type        = string
  default     = "eastus2"
  nullable    = false

  validation {
    condition     = contains(["eastus2", "eastus", "centralus", "westus3", "swedencentral"], var.location)
    error_message = "location must be one of the regions the naming module knows an abbreviation for."
  }
}

variable "workload_code" {
  description = "Short code of an agent workload, which has one landing zone (for example sta, ADR-052). Null returns no landing-zone or agent names."
  type        = string
  default     = null

  validation {
    condition     = var.workload_code == null || can(regex("^[a-z][a-z0-9]{1,5}$", coalesce(var.workload_code, "x")))
    error_message = "workload_code must be 2-6 lowercase letters or digits, starting with a letter."
  }
}

variable "workload_repository_name" {
  description = "Azure Repos name of the workload's repository (service connection and environment names follow it)."
  type        = string
  default     = "agent-staff-assistant"
  nullable    = false
}

variable "agent_codes" {
  description = "Codes of the workload's agents (for example asst): each gets its per-agent names in the output `agents` (Container App, test job, identity, Foundry project), next to the landing zone's names (ADR-052)."
  type        = list(string)
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for c in var.agent_codes : can(regex("^[a-z][a-z0-9]{1,7}$", c))]) && length(distinct(var.agent_codes)) == length(var.agent_codes)
    error_message = "Each agent code must be 2-8 lowercase letters or digits, starting with a letter, and appear once."
  }
  # id-agent-<workload>-probe-<env>-<region> is the landing zone's probe identity (test T4).
  validation {
    condition     = !contains(var.agent_codes, "probe")
    error_message = "probe is reserved: the landing zone's probe identity is id-agent-<workload>-probe-<env>-<region>."
  }
  # The longest per-agent name, caj-agent-<workload>-<agent>-test-prod, is a Container Apps job: 32 characters at most.
  validation {
    condition     = length(var.agent_codes) == 0 || (var.workload_code != null && alltrue([for c in var.agent_codes : length("caj-agent-${coalesce(var.workload_code, "x")}-${c}-test-prod") <= 32]))
    error_message = "Agent codes need workload_code, and workload code plus agent code may hold 11 characters at most (caj-agent-<workload>-<agent>-test-prod: Container Apps names are 32 characters at most)."
  }
}
