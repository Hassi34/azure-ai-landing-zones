# Builds avm-ptn-alz's `policy_assignments_to_modify` from the assignment names of the unmodified
# architecture (platform ADR-0203). Pure logic, no providers — tested from ../../tests.
#
# - DoNotEnforce: every assignment in the tree is audit-only (platform ADR-0030).
# - Default: library enforcement modes return; assignments whose names start with one of
#   `tailored_prefixes` are enforced at the `tailored_scopes` (platform ADR-0076).
# - Parameter and override changes are applied only to assignments that exist (the alz provider
#   rejects modifications of unknown assignments).

terraform {
  required_version = "~> 1.14"
}

variable "assignment_names" {
  type        = map(list(string))
  description = "Management group ID => assignment names, from the unmodified architecture."
}

variable "enforcement_mode" {
  type        = string
  description = "DoNotEnforce or Default."

  validation {
    condition     = contains(["DoNotEnforce", "Default"], var.enforcement_mode)
    error_message = "enforcement_mode must be DoNotEnforce or Default."
  }
}

variable "tailored_scopes" {
  type        = list(string)
  description = "Management group IDs whose tailored guardrails are enforced when enforcement_mode is Default."
  default     = []
}

variable "tailored_prefixes" {
  type        = list(string)
  description = "Assignment name prefixes enforced at the tailored scopes."
  default     = ["Enforce-GR-"]
}

variable "parameter_mods" {
  type        = map(map(map(string)))
  description = "Management group ID => assignment => parameter => jsonencode({ value = ... })."
  default     = {}
}

variable "override_mods" {
  type = map(map(list(object({
    kind  = string
    value = string
    override_selectors = list(object({
      kind = string
      in   = optional(set(string))
    }))
  }))))
  description = "Management group ID => assignment => policy assignment overrides."
  default     = {}
}

locals {
  enforcement = {
    for mg_id, names in var.assignment_names : mg_id => {
      for name in names : name => (
        var.enforcement_mode == "DoNotEnforce" ? "DoNotEnforce" :
        contains(var.tailored_scopes, mg_id) && anytrue([for p in var.tailored_prefixes : startswith(name, p)]) ? "Default" : null
      )
    }
  }
}

output "policy_assignments_to_modify" {
  description = "Input for avm-ptn-alz `policy_assignments_to_modify`."
  value = {
    for mg_id, names in var.assignment_names : mg_id => {
      policy_assignments = {
        for name in names : name => {
          enforcement_mode = local.enforcement[mg_id][name]
          parameters       = try(var.parameter_mods[mg_id][name], null)
          overrides        = try(var.override_mods[mg_id][name], null)
        }
        if local.enforcement[mg_id][name] != null || can(var.parameter_mods[mg_id][name]) || can(var.override_mods[mg_id][name])
      }
    }
  }
}
