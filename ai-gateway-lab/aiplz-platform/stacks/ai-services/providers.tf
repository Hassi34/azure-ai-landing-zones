# Credentials come from the environment (ADO workload identity federation in pipelines).
provider "azurerm" {
  subscription_id                 = var.subscription_id
  tenant_id                       = var.tenant_id
  storage_use_azuread             = true
  resource_provider_registrations = "none"

  features {
    cognitive_account {
      # A destroyed account stays soft-deleted for 48 hours, holding its name and model quota. Purging needs a
      # subscription-scoped right the pipeline identities do not have, so it is off by default; the full teardown
      # purges by hand (guide page 14).
      purge_soft_delete_on_destroy = var.purge_soft_deleted_on_destroy
    }
  }
}

# The pipeline identities cannot register resource providers; the owner did once.
provider "azapi" {
  subscription_id            = var.subscription_id
  tenant_id                  = var.tenant_id
  skip_provider_registration = true
}
