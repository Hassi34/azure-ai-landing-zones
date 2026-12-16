terraform {
  required_version = "~> 1.14"

  # Internal module of the vending root; versions are pinned exactly by the root (platform ADR-0016).
  required_providers {
    azapi = {
      source  = "Azure/azapi"
      version = ">= 2.13.0, < 3.0.0"
    }
    azuredevops = {
      source  = "microsoft/azuredevops"
      version = ">= 1.16.0, < 2.0.0"
    }
    modtm = {
      source  = "Azure/modtm"
      version = ">= 0.4.0, < 1.0.0"
    }
    random = {
      source  = "hashicorp/random"
      version = ">= 3.9.1, < 4.0.0"
    }
    time = {
      source  = "hashicorp/time"
      version = ">= 0.14.2, < 1.0.0"
    }
  }
}
