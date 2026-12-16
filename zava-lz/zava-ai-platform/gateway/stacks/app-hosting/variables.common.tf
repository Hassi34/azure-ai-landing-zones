# =============================================================================
# Common inputs — IDENTICAL in every stack (scripts/ci/check-common-vars.sh).
# Values come from zava-ai-gateway-config/<env>/common.tfvars.
# =============================================================================

variable "workload" {
  description = "Short workload code used in every resource name (2-8 lowercase letters or digits); Zava: aigw."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]{2,8}$", var.workload))
    error_message = "workload must be 2-8 lowercase letters or digits."
  }
}

variable "environment" {
  description = "Environment code used in every resource name and the Environment tag: dev or prod."
  type        = string

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod (ai-platform ADR-0003)."
  }
}

# tflint-ignore: terraform_unused_declarations # not every stack uses every common input
variable "location" {
  description = "Primary Azure region: eastus2 (platform ADR-0022); centralus is reserved for DR."
  type        = string

  validation {
    condition     = contains(["eastus2", "centralus"], var.location)
    error_message = "location must be eastus2 or centralus."
  }
}

variable "subscription_id" {
  description = "Workload subscription ID (sub-aigw-<env>)."
  type        = string

  validation {
    condition     = can(regex("^[0-9a-f]{8}-([0-9a-f]{4}-){3}[0-9a-f]{12}$", var.subscription_id))
    error_message = "subscription_id must be a GUID."
  }
}

variable "naming" {
  description = <<-EOT
    Naming inputs shared by all stacks (modules/naming, zava-platform/modules/naming).
      instance        Instance number of the non-unique names (001).
      unique_seed     4 lowercase letters/digits replacing the derived suffix of globally unique
                      names; null = derived from subscription_id, workload, environment and location.
      name_overrides  logical role => explicit name (e.g. { apim = "apim-aigw-prod-eus2-001" }).
  EOT
  type = object({
    instance       = optional(number, 1)
    unique_seed    = optional(string)
    name_overrides = optional(map(string), {})
  })
  default  = {}
  nullable = false
}

# tflint-ignore: terraform_unused_declarations # not every stack uses every common input
variable "tagging" {
  description = <<-EOT
    Mandatory healthcare tags (platform ADR-0021) of every resource; Environment comes from
    `environment` and ManagedBy from the stack.
      criticality  null = Tier1 for prod, Tier2 otherwise (platform ADR-0063).
  EOT
  type = object({
    owner               = optional(string, "AI-Platform-Ops")
    cost_center         = optional(string, "ai-platform")
    application         = optional(string, "ai-gateway")
    data_classification = optional(string, "PHI")
    criticality         = optional(string)
    compliance_scope    = optional(string, "HIPAA")
  })
  default  = {}
  nullable = false
}

# tflint-ignore: terraform_unused_declarations # not every stack uses every common input
variable "tags" {
  description = "Extra tags merged after the mandatory healthcare set (a tag that repeats a mandatory name, in any case, is ignored)."
  type        = map(string)
  default     = {}
  nullable    = false

  validation {
    condition     = length(distinct([for k in keys(var.tags) : lower(k)])) == length(var.tags)
    error_message = "tags must not contain names that differ only in case (Azure tag names are case-insensitive)."
  }
}

# tflint-ignore: terraform_unused_declarations # not every stack uses every common input
variable "enable_telemetry" {
  description = "Enable AVM module telemetry (azure/modtm). See https://aka.ms/avm/telemetryinfo."
  type        = bool
  default     = false
}

# tflint-ignore: terraform_unused_declarations # not every stack uses every common input
variable "network_mode" {
  description = <<-EOT
    alz_spoke   Zava: stacks/network adds subnets + NSGs to the VNet subscription vending created,
                found by name with its route table (platform ADR-0077).
    greenfield  stacks/network creates the VNet, subnets, NSGs and private DNS zones (upstream; not used).
    byo         no network stack; platform.tfvars carries all IDs (upstream; not used).
  EOT
  type        = string
  default     = "greenfield" # upstream default kept for its tests; common.tfvars sets alz_spoke

  validation {
    condition     = contains(["greenfield", "alz_spoke", "byo"], var.network_mode)
    error_message = "network_mode must be greenfield, alz_spoke or byo."
  }
}
