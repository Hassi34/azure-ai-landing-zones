# Signed in with workload identity federation through the vended service connections
# sc-portal-<env>-plan|apply (platform ADR-0115); ARM_TENANT_ID / ARM_SUBSCRIPTION_ID (sub-portal) /
# ARM_CLIENT_ID come from the variable group vg-portal-<env>. No subscription ID is committed.

provider "azurerm" {
  features {}

  storage_use_azuread = true

  # The apply identity holds rights on its environment's resource groups only; vending registers the
  # resource providers (vending/environments/prod/landing-zones/portal.yaml).
  resource_provider_registrations = "none"
}

provider "azapi" {}

# Reads app-portal-<env> and app-aigw-<env> by display name (platform ADR-0080); needs Microsoft Graph
# Application.Read.All for the portal's pipeline identities (docs/handover-to-platform.md), or the client
# IDs in var.entra.
provider "azuread" {}
