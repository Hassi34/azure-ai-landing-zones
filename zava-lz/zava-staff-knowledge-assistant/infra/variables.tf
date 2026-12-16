variable "environment" {
  type        = string
  description = "dev or prod (sub-ska-dev / sub-ska-prod, both in zava-corp-phi)."
  nullable    = false

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "location" {
  type        = string
  description = "Region of the vended spoke."
  default     = "eastus2"
  nullable    = false
}

variable "ai_gateway_endpoint" {
  type        = string
  description = "Gateway URL of the same environment's APIM, https://apim-aigw-<env>-eus2-<sfx>.azure-api.net (gateway-names; ska ADR-0102). Placeholders such as xxxx stop the plan."
  nullable    = false

  validation {
    condition     = can(regex("^https://apim-aigw-${var.environment}-eus2-[0-9a-f]{4}\\.azure-api\\.net$", var.ai_gateway_endpoint))
    error_message = "ai_gateway_endpoint must be https://apim-aigw-<environment>-eus2-<4 hex>.azure-api.net for the same environment (no trailing slash, no placeholder)."
  }
}

variable "ai_gateway_audience" {
  type        = string
  description = "Identifier URI of app-aigw-<env> (api://<client-id>, platform ADR-0108); the project identity needs its Model.Invoke app role."
  nullable    = false

  validation {
    condition     = can(regex("^api://[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.ai_gateway_audience)) && var.ai_gateway_audience != "api://00000000-0000-0000-0000-000000000000"
    error_message = "ai_gateway_audience must be api://<client-id of app-aigw-<env>> (not the all-zero placeholder)."
  }
}

variable "ai_gateway_models" {
  type = list(object({
    name          = string
    model_name    = string
    model_version = string
    format        = optional(string, "OpenAI")
  }))
  description = "Models the assistant's access contract (ska-assistant) allows; the agent uses gpt-5-nano (ska ADR-0004)."
  nullable    = false

  validation {
    condition     = contains([for m in var.ai_gateway_models : m.name], "gpt-5-nano")
    error_message = "The ska-assistant contract allows gpt-5-nano; the agent definition uses it."
  }
}

variable "ai_gateway_subscription_key" {
  type        = string
  description = "Key of the ska-assistant access contract. The pipeline reads SKA-ASSISTANT-LLM-KEY from the gateway Key Vault and sets TF_VAR_ai_gateway_subscription_key in both plan and apply jobs (ska ADR-0102); it is ephemeral and never stored."
  sensitive   = true
  ephemeral   = true
}

variable "ai_gateway_subscription_key_version" {
  type        = number
  description = "Increase after the contract key is rotated or the contract is recreated (writes the key into the Foundry connection again)."
  default     = 1
  nullable    = false
}

variable "enable_container_apps" {
  type        = bool
  description = "Container Apps environment (lab toggle, platform ADR-0059). Off: the assistant is a prompt agent."
  default     = false
  nullable    = false
}

variable "enable_durable_task_scheduler" {
  type        = bool
  description = "Durable Task Scheduler for human-approval workflows; needs enable_container_apps."
  default     = false
  nullable    = false
}
