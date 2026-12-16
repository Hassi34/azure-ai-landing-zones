variable "model_deployments" {
  description = <<-EOT
    Deployment name => model (ADR-009). capacity in thousands of TPM; the split of the trial's quota is data.py QUOTA
    (gpt-5-mini 500K: dev 100K, prod 300K; text-embedding-3-small 1,000K: dev 100K, prod 300K).
  EOT
  type = map(object({
    model_name    = string
    model_version = string
    sku_name      = string
    capacity      = number
  }))
  nullable = false
}

variable "deid_enabled" {
  description = <<-EOT
    Create the optional Azure Health Data Services de-identification service (ADR-048): a second PII/PHI detector for
    the gateway. Off in the lab (trial credit, one more build); the same value in this environment's network.tfvars
    and gateway.tfvars, and in aiplz-gateway-config's environments/<env>. Needs the resource provider
    Microsoft.HealthDataAIServices registered (guide step 1.3).
  EOT
  type        = bool
  default     = false
  nullable    = false
}

variable "purge_soft_deleted_on_destroy" {
  description = "Purge the Foundry account when it is destroyed (needs Microsoft.CognitiveServices/locations/resourceGroups/deletedAccounts/delete at subscription scope)."
  type        = bool
  default     = false
  nullable    = false
}
