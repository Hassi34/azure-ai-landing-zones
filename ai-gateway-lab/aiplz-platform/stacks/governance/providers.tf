# Applied with the prod platform connections (brief §5.11): the prod apply identity holds Resource Policy
# Contributor and Cost Management Contributor on the subscription (ADR-030). Credentials come from the environment.
provider "azurerm" {
  subscription_id                 = var.subscription_id
  tenant_id                       = var.tenant_id
  storage_use_azuread             = true
  resource_provider_registrations = "none"

  features {}
}
