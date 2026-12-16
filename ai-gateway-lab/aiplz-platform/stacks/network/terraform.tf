terraform {
  required_version = ">= 1.11, < 2.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.15"
    }
  }

  # Partial backend (brief §5.2): pipelines pass tenant, subscription, resource group, storage account, container
  # tfstate-platform, key <env>/network.tfstate, use_azuread_auth = true and use_oidc = true with -backend-config.
  backend "azurerm" {}
}
