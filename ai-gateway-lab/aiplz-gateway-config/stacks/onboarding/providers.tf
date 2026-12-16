# Authentication comes from the environment: ADO workload identity federation in pipelines (ARM_USE_OIDC and
# friends), never a secret. Resource providers are registered by the owner (v5 default: none).
provider "azurerm" {
  features {}

  storage_use_azuread             = true
  subscription_id                 = var.subscription_id
  resource_provider_registrations = "none"
}

provider "azapi" {
  subscription_id = var.subscription_id
  tenant_id       = var.tenant_id
}
