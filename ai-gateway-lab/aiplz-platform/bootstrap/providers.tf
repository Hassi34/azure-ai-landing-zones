# The bootstrap is the one configuration a person runs (guide 2.2): Azure and Entra through `az login` (Azure CLI
# authentication), Azure DevOps through a one-day personal access token in AZDO_PERSONAL_ACCESS_TOKEN. Nothing
# secret is written to a file or to state.

provider "azurerm" {
  tenant_id       = var.tenant_id
  subscription_id = var.subscription_id

  # The state account has shared keys off (brief §5.2): any data-plane call must use Entra ID.
  storage_use_azuread = true

  # The owner registers resource providers by hand (guide 1.3); v5's default is the same.
  resource_provider_registrations = "none"

  features {
    resource_group {
      # Full teardown removes the bootstrap last; a resource group that still holds something is a mistake.
      prevent_deletion_if_contains_resources = true
    }
    storage {
      # Containers are created through Azure Resource Manager (storage_account_id), so the bootstrap never needs a
      # data-plane role on the account it creates.
      data_plane_available = false
    }
  }
}

provider "azuread" {
  tenant_id = var.tenant_id
}

provider "azuredevops" {
  org_service_url = var.azure_devops_org_url
  # Token: AZDO_PERSONAL_ACCESS_TOKEN (README, PAT scopes).
}
