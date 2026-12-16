terraform {
  # .terraform-version pins the CLI used by pipelines (1.16.x); this constraint keeps local runs working.
  required_version = "~> 1.14"

  # Exact provider pins (platform ADR-0016, ADR-0060, ADR-0101); .terraform.lock.hcl is committed.
  # No azurerm: everything vending creates lives in many subscriptions, so it uses AzAPI with explicit
  # parent IDs (platform ADR-0250).
  required_providers {
    azapi = {
      source  = "Azure/azapi"
      version = "2.13.0"
    }
    azuread = {
      source  = "hashicorp/azuread"
      version = "3.10.0"
    }
    azuredevops = {
      source  = "microsoft/azuredevops"
      version = "1.16.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "3.9.1"
    }
    modtm = {
      source  = "Azure/modtm"
      version = "0.4.0"
    }
    time = {
      source  = "hashicorp/time"
      version = "0.14.2"
    }
  }
}
