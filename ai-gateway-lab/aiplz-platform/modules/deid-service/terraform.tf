terraform {
  required_version = ">= 1.11, < 2.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = ">= 5.15, < 6.0"
    }
    # azurerm 5.x has no resource for Microsoft.HealthDataAIServices/deidServices (checked in its 5.16 schema).
    azapi = {
      source  = "azure/azapi"
      version = ">= 2.14, < 3.0"
    }
  }
}
