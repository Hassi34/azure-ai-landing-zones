variable "onboarding_dir" {
  description = "Path to onboarding/<env> (the pipelines pass the absolute path as TF_VAR_onboarding_dir). The caller registry includes exactly the <app>.yaml files found there."
  type        = string
  nullable    = false
}

variable "model_deployments" {
  description = "Model deployments of this environment's Foundry account (created by aiplz-platform/stacks/ai-services). Onboarding files may list only these; scripts/check_onboarding.py reads this list from environments/<env>/apis.tfvars."
  type        = list(string)
  nullable    = false

  validation {
    condition     = length(var.model_deployments) >= 1 && length(distinct(var.model_deployments)) == length(var.model_deployments)
    error_message = "model_deployments must list at least one deployment, each once."
  }
  validation {
    condition     = alltrue([for m in var.model_deployments : can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$", m))])
    error_message = "model_deployments must be deployment names (letters, digits, '.', '_', '-')."
  }
}

variable "deid_enabled" {
  description = "Whether the environment runs the optional Azure Health Data Services de-identification service (aiplz-platform deid_enabled; the same value as environments/<env>/onboarding.tfvars). Then the PII step can call it for apps with detector deid (ADR-048)."
  type        = bool
  nullable    = false
}

variable "foundry_agents_enabled" {
  description = "Whether the environment has Foundry prompt agents (aiplz-platform foundry_agents_enabled, which opens the gateway's public access; the same value as environments/<env>/onboarding.tfvars). Then the azure-openai-foundry API exists at /foundry/openai for onboarding files of kind foundry-project (ADR-050)."
  type        = bool
  nullable    = false
}

variable "usage_pipeline_enabled" {
  description = "Whether the environment runs the per-request usage pipeline (aiplz-platform usage_pipeline_enabled, ADR-051; the same value as environments/<env>/onboarding.tfvars). Then both APIs send one usage event per request (fragment aiplz-usage-event) to the platform's Event Hubs logger usage-eventhub-logger."
  type        = bool
  nullable    = false
}

variable "private_source_ranges" {
  description = "The platform's private address ranges (aiplz-platform environment_address_block: the hub and every landing zone VNet of the environment). The private API answers 403 private_access_only to any other source that did not come through the private endpoint (ADR-050)."
  type        = list(string)
  nullable    = false

  validation {
    condition     = length(var.private_source_ranges) >= 1 && alltrue([for c in var.private_source_ranges : try(can(regex("^[0-9.]+/[0-9]+$", c)) && cidrhost(c, 0) == split("/", c)[0], false)])
    error_message = "private_source_ranges must list IPv4 CIDR blocks written with their network address (for example 10.60.0.0/20)."
  }
  validation {
    # Private (RFC 1918) ranges only: a public range here would let the internet in.
    condition = alltrue([for c in var.private_source_ranges : try(
      (tonumber(split("/", c)[1]) >= 8 && cidrhost("${split("/", c)[0]}/8", 0) == "10.0.0.0") ||
      (tonumber(split("/", c)[1]) >= 12 && cidrhost("${split("/", c)[0]}/12", 0) == "172.16.0.0") ||
      (tonumber(split("/", c)[1]) >= 16 && cidrhost("${split("/", c)[0]}/16", 0) == "192.168.0.0"),
    false)])
    error_message = "private_source_ranges must be private (RFC 1918) ranges: 10.0.0.0/8, 172.16.0.0/12 or 192.168.0.0/16."
  }
}

variable "content_safety" {
  description = <<-EOT
    llm-content-safety settings (policy 4). Prompt Shields always run when an app's file asks for content safety.
      output_type        FourSeverityLevels (thresholds 0, 2, 4, 6) or EightSeverityLevels (0-7)
      categories         harm category => threshold at which a prompt is blocked
      check_completions  also check completions (enforce-on-completions; adds a Content Safety call per answer)
  EOT
  type = object({
    output_type       = optional(string, "FourSeverityLevels")
    categories        = optional(map(number), { Hate = 4, SelfHarm = 4, Sexual = 4, Violence = 4 })
    check_completions = optional(bool, false)
  })
  default  = {}
  nullable = false

  validation {
    condition     = contains(["FourSeverityLevels", "EightSeverityLevels"], var.content_safety.output_type)
    error_message = "content_safety.output_type must be FourSeverityLevels or EightSeverityLevels."
  }
  validation {
    condition     = length(setsubtract(keys(var.content_safety.categories), ["Hate", "SelfHarm", "Sexual", "Violence"])) == 0 && length(var.content_safety.categories) >= 1
    error_message = "content_safety.categories keys must be among Hate, SelfHarm, Sexual and Violence."
  }
  validation {
    condition = alltrue([
      for t in values(var.content_safety.categories) :
      var.content_safety.output_type == "FourSeverityLevels" ? contains([0, 2, 4, 6], t) : (t >= 0 && t <= 7 && floor(t) == t)
    ])
    error_message = "content_safety.categories thresholds must be 0, 2, 4 or 6 (FourSeverityLevels) or 0-7 (EightSeverityLevels)."
  }
}

variable "openai_circuit_breaker" {
  description = "Circuit breaker of the Foundry OpenAI backend (modules/apim-backend circuit_breaker; null = none)."
  type = object({
    failure_count      = optional(number, 3)
    failure_interval   = optional(string, "PT5M")
    trip_duration      = optional(string, "PT1M")
    accept_retry_after = optional(bool, true)
    error_reasons      = optional(list(string), ["Server errors"])
    status_code_ranges = optional(list(object({ min = number, max = number })), [{ min = 429, max = 429 }, { min = 500, max = 503 }])
  })
  default = {}
}

variable "diagnostic_sampling_percentage" {
  description = "Share of gateway requests traced to App Insights (errors are always logged; bodies never)."
  type        = number
  default     = 100
  nullable    = false

  validation {
    condition     = var.diagnostic_sampling_percentage >= 0 && var.diagnostic_sampling_percentage <= 100
    error_message = "diagnostic_sampling_percentage must be between 0 and 100."
  }
}

variable "all_access_subscription_id" {
  description = "ID of APIM's built-in all-access subscription, which this stack suspends (ADR-053; master, confirmed on the first deployment). null leaves it alone; the app fragments refuse its key either way (403 subscription_mismatch)."
  type        = string
  default     = "master"

  validation {
    condition     = var.all_access_subscription_id == null || can(regex("^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$", var.all_access_subscription_id))
    error_message = "all_access_subscription_id must be a subscription ID such as master, or null."
  }
}
