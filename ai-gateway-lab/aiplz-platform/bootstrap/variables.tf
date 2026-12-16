variable "tenant_id" {
  description = "Entra tenant of the lab. Service connections, federated credentials and the backend use it."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.tenant_id))
    error_message = "tenant_id must be a GUID."
  }
}

variable "subscription_id" {
  description = "The lab's single subscription (sub-platform). The global-name suffix is derived from it (ADR-032)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "subscription_id must be a GUID."
  }
}

variable "subscription_name" {
  description = "Display name of the subscription, shown on every Azure DevOps service connection."
  type        = string
  default     = "sub-platform"
  nullable    = false

  validation {
    condition     = length(trimspace(var.subscription_name)) > 0
    error_message = "subscription_name must not be empty."
  }
}

variable "location" {
  description = "Azure region of every resource the bootstrap creates (programmatic name)."
  type        = string
  default     = "eastus2"
  nullable    = false

  validation {
    condition     = var.location == "eastus2"
    error_message = "The lab runs in eastus2 only (the governance stack's Allowed locations policy says the same)."
  }
}

variable "name_suffix" {
  description = "Override of the derived global-name suffix. Leave null; set it only to move off a name still held by a soft-deleted resource."
  type        = string
  default     = null

  validation {
    condition     = var.name_suffix == null || can(regex("^[a-z0-9]{4,6}$", coalesce(var.name_suffix, "x")))
    error_message = "name_suffix must be 4-6 lowercase letters or digits."
  }
}

variable "persona_group_object_ids" {
  description = "Object IDs of the four platform persona Entra groups created in guide step 1.9 (grp-aiplz-platform-engineers, grp-aiplz-gateway-operators, grp-aiplz-security, grp-aiplz-finops). Each agent workload's developers group is in agent_workloads."
  type = object({
    platform_engineers = string
    gateway_operators  = string
    security           = string
    finops             = string
  })
  nullable = false

  validation {
    condition = alltrue([
      for id in values(var.persona_group_object_ids) :
      can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", id))
    ])
    error_message = "Every persona group object ID must be a GUID."
  }

  validation {
    condition     = length(distinct([for id in values(var.persona_group_object_ids) : lower(id)])) == 4
    error_message = "The four persona groups must be four different groups."
  }
}

variable "agent_workloads" {
  description = "Workload vending (ADR-047, ADR-052): per agent workload (one owner, one data and compliance scope; it may hold several agents) an Azure DevOps project, its repository, pipelines, service connections, environments and variable groups, plus its Azure resource groups (one landing zone per environment), registry, pipeline identities and state container. Key = workload code."
  type = map(object({
    repository_name            = string               # agent-staff-assistant (one repository, several agents)
    developers_group_object_id = string               # grp-agent-<code>-devs
    project_name               = optional(string)     # default "agent-<code>"
    branch_policies            = optional(bool, true) # false while a newly vended workload's repository is empty
  }))
  # No default: an empty or forgotten map would plan to destroy every agent workload's resources.
  nullable = false

  validation {
    condition     = alltrue([for code in keys(var.agent_workloads) : can(regex("^[a-z][a-z0-9]{1,5}$", code))])
    error_message = "Each agent_workloads key (the workload code) must be 2-6 lowercase letters or digits, starting with a letter."
  }

  validation {
    condition     = alltrue([for wl in values(var.agent_workloads) : can(regex("^agent-[a-z0-9-]{2,40}$", wl.repository_name))])
    error_message = "Each repository_name must be agent-<2-40 lowercase letters, digits or hyphens>."
  }

  validation {
    condition = alltrue([
      for wl in values(var.agent_workloads) :
      can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", wl.developers_group_object_id))
    ])
    error_message = "Each developers_group_object_id must be a GUID."
  }

  validation {
    condition = alltrue([
      for wl in values(var.agent_workloads) :
      wl.project_name == null || can(regex("^[A-Za-z0-9][A-Za-z0-9 ._-]{0,62}$", coalesce(wl.project_name, "x")))
    ])
    error_message = "Each project_name must be 1-63 letters, digits, spaces, dots, underscores or hyphens."
  }

  validation {
    condition     = length(distinct([for wl in values(var.agent_workloads) : wl.repository_name])) == length(var.agent_workloads)
    error_message = "Two agent workloads cannot share a repository name."
  }

  # Project names are unique in the organisation, the platform project included.
  validation {
    condition = length(distinct(concat(
      [lower(var.azure_devops_project_name)],
      [for code, wl in var.agent_workloads : lower(coalesce(wl.project_name, "agent-${code}"))],
    ))) == length(var.agent_workloads) + 1
    error_message = "Each agent workload needs its own Azure DevOps project name, different from azure_devops_project_name."
  }

  # A developers group is that team's identity: Readers in the platform project, owners of one project only.
  validation {
    condition = length(distinct(concat(
      [for id in values(var.persona_group_object_ids) : lower(id)],
      [for wl in values(var.agent_workloads) : lower(wl.developers_group_object_id)],
    ))) == length(var.agent_workloads) + 4
    error_message = "Each agent workload needs its own developers group, different from the persona groups and from every other workload's."
  }
}

variable "azure_devops_org_url" {
  description = "URL of the Azure DevOps organisation, for example https://dev.azure.com/contoso-healthcare."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^https://dev\\.azure\\.com/[A-Za-z0-9][A-Za-z0-9-]{0,48}[A-Za-z0-9]$", var.azure_devops_org_url))
    error_message = "azure_devops_org_url must look like https://dev.azure.com/<organisation> (no trailing slash)."
  }
}

variable "azure_devops_project_name" {
  description = "Name of the platform team's Azure DevOps project (aiplz-platform, aiplz-gateway-config, lab-up, lab-down). Each agent workload gets its own project (agent_workloads)."
  type        = string
  default     = "ai-platform"
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9 ._-]{0,62}$", var.azure_devops_project_name))
    error_message = "azure_devops_project_name must be 1-63 letters, digits, spaces, dots, underscores or hyphens."
  }
}

variable "enable_branch_policies" {
  description = "Create the branch policies on main. False for the first apply: a policy would refuse the first push (guide step 2.4 switches it on). An agent workload's repository gets them only while its own branch_policies is true as well."
  type        = bool
  default     = false
  nullable    = false
}

variable "approvals_require_every_group" {
  description = "True: every listed persona group must approve a prod deployment (four-eyes). False (solo lab default): one approval from any listed group is enough."
  type        = bool
  default     = false
  nullable    = false
}

variable "approval_timeout_minutes" {
  description = "How long a prod deployment waits for its approval before it fails."
  type        = number
  default     = 1440
  nullable    = false

  validation {
    condition     = var.approval_timeout_minutes >= 10 && var.approval_timeout_minutes <= 43200
    error_message = "approval_timeout_minutes must be between 10 and 43200 (30 days)."
  }
}

variable "state_retention_days" {
  description = "Soft-delete retention of state blobs and containers, in days."
  type        = number
  default     = 30
  nullable    = false

  validation {
    condition     = var.state_retention_days >= 7 && var.state_retention_days <= 365
    error_message = "state_retention_days must be between 7 and 365."
  }
}

variable "rbac_propagation_wait" {
  description = "Pause after the data-plane role assignments so the first `terraform init -migrate-state` does not meet 403 AuthorizationPermissionMismatch (Citadel waits 120 s)."
  type        = string
  default     = "120s"
  nullable    = false

  validation {
    condition     = can(regex("^[0-9]+s$", var.rbac_propagation_wait))
    error_message = "rbac_propagation_wait must be a number of seconds such as 120s."
  }
}

variable "extra_tags" {
  description = "Tags added to the standard lab tags on every resource the bootstrap creates."
  type        = map(string)
  default     = {}
  nullable    = false
}
