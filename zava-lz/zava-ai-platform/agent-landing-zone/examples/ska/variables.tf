variable "environment" {
  type        = string
  description = "dev or prod (sub-ska-dev / sub-ska-prod)."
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
  description = "Gateway URL of the environment's APIM (from the access contract in zava-ai-gateway-config)."
  nullable    = false
}

variable "ai_gateway_audience" {
  type        = string
  description = "Identifier URI of app-aigw-<env> (platform ADR-0108); the project identity needs its Model.Invoke app role."
  nullable    = false
}

variable "ai_gateway_models" {
  type = list(object({
    name          = string
    model_name    = string
    model_version = string
    format        = optional(string, "OpenAI")
  }))
  description = "Models the assistant's access contract allows (ska ADR-0004)."
  nullable    = false
}

variable "ai_gateway_subscription_key" {
  type        = string
  description = "Subscription key of the assistant's access contract. Set TF_VAR_ai_gateway_subscription_key from a Key Vault-backed secret variable in both plan and apply jobs; it is ephemeral and never stored."
  sensitive   = true
  ephemeral   = true
}

variable "ai_gateway_subscription_key_version" {
  type        = number
  description = "Increase after the key is rotated."
  default     = 1
  nullable    = false
}

variable "enable_container_apps" {
  type        = bool
  description = "Container Apps environment (lab toggle, platform ADR-0059)."
  default     = false
  nullable    = false
}

variable "enable_durable_task_scheduler" {
  type        = bool
  description = "Durable Task Scheduler for human-approval workflows; needs enable_container_apps."
  default     = false
  nullable    = false
}
