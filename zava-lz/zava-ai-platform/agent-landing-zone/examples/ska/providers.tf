# Signed in with workload identity federation through the vended service connection (platform ADR-0115);
# ARM_TENANT_ID / ARM_SUBSCRIPTION_ID / ARM_CLIENT_ID come from the variable group vg-ska-<env>.

provider "azurerm" {
  features {}

  storage_use_azuread = true

  # The landing zone's apply identity has no subscription-wide rights to register providers; vending
  # registers them (list in the template README).
  resource_provider_registrations = "none"
}

provider "azapi" {}
