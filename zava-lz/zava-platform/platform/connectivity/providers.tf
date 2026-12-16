# sub-platform (platform ADR-0034, ADR-0067, ADR-0120). The apply identity owns it (platform ADR-0097)
# and registers what this root uses. Bootstrap's vending identities live here too.
provider "azurerm" {
  features {
    virtual_machine {
      # The jumpbox is disposable (lab toggle); don't keep its OS disk.
      delete_os_disk_on_deletion = true
    }
  }

  subscription_id                 = var.subscription_ids.platform
  resource_provider_registrations = "core"
  resource_providers_to_register = [
    "Microsoft.Insights",
    "Microsoft.Network",
    "Microsoft.DevTestLab",
  ]
}

provider "azapi" {
  subscription_id            = var.subscription_ids.platform
  skip_provider_registration = true
}
