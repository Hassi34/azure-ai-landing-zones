variable "onboarding_file" {
  description = <<-EOT
    Path to onboarding/<env>/<app>.yaml (the pipelines pass the absolute path as TF_VAR_onboarding_file). If the
    file has been deleted, this root plans the removal of everything its state owns (offboarding, ADR-037). The
    landing zone the file names is read from onboarding/<env>/landing-zones/<landing_zone>.yaml next to it (ADR-052).
  EOT
  type        = string
  nullable    = false

  validation {
    condition     = endswith(var.onboarding_file, ".yaml")
    error_message = "onboarding_file must be an onboarding/<env>/<app>.yaml path."
  }
}

variable "model_deployments" {
  description = "Model deployments of this environment (the same list as environments/<env>/apis.tfvars; scripts/check_onboarding.py fails if they differ)."
  type        = list(string)
  nullable    = false

  validation {
    condition     = length(var.model_deployments) >= 1 && length(distinct(var.model_deployments)) == length(var.model_deployments)
    error_message = "model_deployments must list at least one deployment, each once."
  }
}

variable "global_model_deployments" {
  description = "The Global deployments among model_deployments (aiplz-platform ai-services sku_name GlobalStandard). A Global deployment may process prompts in any Azure region, so a highly_confidential app that calls one gets a warning (check phi_on_global_deployment, ADR-048)."
  type        = list(string)
  nullable    = false

  validation {
    condition     = length(setsubtract(var.global_model_deployments, var.model_deployments)) == 0
    error_message = "global_model_deployments must list deployments of model_deployments only."
  }
}

variable "deid_enabled" {
  description = "Whether the environment runs the Azure Health Data Services de-identification service (aiplz-platform deid_enabled; the same value as environments/<env>/apis.tfvars). Only then may an onboarding file choose detector deid (ADR-048)."
  type        = bool
  nullable    = false
}

variable "foundry_agents_enabled" {
  description = "Whether the environment has the gateway's Foundry entrance (aiplz-platform foundry_agents_enabled; the same value as environments/<env>/apis.tfvars). Only then may an onboarding file be of kind foundry-project (ADR-050)."
  type        = bool
  nullable    = false
}

variable "usage_pipeline_enabled" {
  description = "Whether the environment runs the per-request usage pipeline (aiplz-platform usage_pipeline_enabled, ADR-051; the same value as environments/<env>/apis.tfvars). Then the app fragment sends a usage event before its model_not_allowed refusal, through the platform's logger."
  type        = bool
  nullable    = false
}

variable "foundry_inference_api_version" {
  description = "Azure OpenAI API version a Foundry project's gateway connection calls (ADR-050, ADR-053): the version of the contract the gateway's APIs are imported from (apis/azure-openai/openapi-2024-10-21-minimal.json)."
  type        = string
  default     = "2024-10-21"
  nullable    = false

  validation {
    condition     = can(regex("^\\d{4}-\\d{2}-\\d{2}(-preview)?$", var.foundry_inference_api_version))
    error_message = "foundry_inference_api_version must be a dated version such as 2024-10-21."
  }
}
