# Credentials come from the environment (ADO workload identity federation in pipelines).
provider "azurerm" {
  subscription_id                 = var.subscription_id
  tenant_id                       = var.tenant_id
  storage_use_azuread             = true
  resource_provider_registrations = "none"

  features {
    api_management {
      # lab-down destroys this stack every night and lab-up recreates it, usually within 48 hours, while the destroyed
      # service is still soft-deleted: recover it instead of failing on its name. Purging on destroy needs
      # Microsoft.ApiManagement/locations/deletedservices/delete at subscription scope, which the pipeline
      # identities do not have, so it is off unless granted (ADR-035). Recovering needs only the read: the bootstrap's
      # aiplz Deleted API Management Reader lets the apply identity find the deleted service (on a 403 azurerm skips
      # the recovery and the create fails with 409 ServiceAlreadyExistsInSoftDeletedState). Confirmed by lab-up after
      # lab-down on 2026-12-12 and 2026-12-15.
      purge_soft_delete_on_destroy = var.purge_soft_deleted_on_destroy
      recover_soft_deleted         = true
    }
  }
}

provider "azapi" {
  subscription_id            = var.subscription_id
  tenant_id                  = var.tenant_id
  skip_provider_registration = true
}

# Reads app-aigw-<env> by identifier URI: the plan identity needs Graph Application.Read.All (ADR-030).
provider "azuread" {
  tenant_id = var.tenant_id
}
