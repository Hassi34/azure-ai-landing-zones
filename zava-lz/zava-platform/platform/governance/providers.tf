# The ALZ Library is read from ./lib, which depends on platform/alz at the ref in
# lib/alz_library_metadata.json (platform ADR-0028, ADR-0201). The provider signs in with the pipeline's
# ARM_* workload identity variables, like azurerm and azapi.
provider "alz" {
  library_overwrite_enabled = true
  library_references = [
    {
      custom_url = "${path.root}/lib"
    }
  ]
}

# Management group scope resources need no particular subscription; sub-platform is used for lookups of
# vending's identities in sub-platform (platform ADR-0092, ADR-0120). No provider registration: the identity can't register.
provider "azapi" {
  subscription_id            = var.subscription_ids.platform
  skip_provider_registration = true
}

provider "azurerm" {
  features {}

  subscription_id                 = var.subscription_ids.platform
  resource_provider_registrations = "none"
  storage_use_azuread             = true
}
