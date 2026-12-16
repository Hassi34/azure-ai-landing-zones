terraform {
  required_version = ">= 1.11, < 2.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = ">= 5.15, < 6.0"
    }
    # The Foundry project (api-version 2026-07-15-preview: capability settings), its connection to the gateway
    # (authType ProjectManagedIdentity with an audience) and the standard setup's settings have no azurerm resource.
    azapi = {
      source  = "azure/azapi"
      version = ">= 2.14, < 3.0"
    }
  }
}
