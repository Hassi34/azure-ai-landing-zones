# sub-platform (platform ADR-0044, ADR-0120). The apply identity owns it (platform ADR-0097), so it
# registers what this root uses.
provider "azurerm" {
  features {}

  subscription_id                 = var.subscription_ids.platform
  resource_provider_registrations = "core"
  resource_providers_to_register = [
    "Microsoft.Insights",
    "Microsoft.OperationalInsights",
    "Microsoft.OperationsManagement",
    "Microsoft.AlertsManagement",
  ]
}

provider "azapi" {
  subscription_id            = var.subscription_ids.platform
  skip_provider_registration = true
}
