terraform {
  required_version = ">= 1.11, < 2.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.15"
    }
    azapi = {
      source  = "azure/azapi"
      version = "~> 2.14"
    }
    azuread = {
      source  = "hashicorp/azuread"
      version = "~> 3.10"
    }
  }

  # Partial backend (brief §5.2): key <env>/gateway.tfstate in tfstate-platform, passed with -backend-config.
  backend "azurerm" {}
}
