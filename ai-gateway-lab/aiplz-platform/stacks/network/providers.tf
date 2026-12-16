# Credentials come from the environment: ADO workload identity federation in pipelines (ARM_USE_OIDC,
# ARM_CLIENT_ID, ARM_ADO_PIPELINE_SERVICE_CONNECTION_ID, ...). The owner registers resource providers once, so the
# provider never tries (the pipeline identities could not).
provider "azurerm" {
  subscription_id                 = var.subscription_id
  tenant_id                       = var.tenant_id
  storage_use_azuread             = true
  resource_provider_registrations = "none"

  features {}
}
