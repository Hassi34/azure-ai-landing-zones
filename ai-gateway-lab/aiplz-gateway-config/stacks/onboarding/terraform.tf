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
    time = {
      source  = "hashicorp/time"
      version = "~> 0.14"
    }
  }

  # Partial configuration: pipelines pass tenant, subscription, resource group, account, container
  # (tfstate-gateway-config), key, use_azuread_auth and use_oidc with -backend-config (brief 5.2).
  backend "azurerm" {}
}
