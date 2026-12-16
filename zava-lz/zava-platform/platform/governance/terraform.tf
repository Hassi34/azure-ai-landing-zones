terraform {
  # .terraform-version (repository root) pins the CLI used by pipelines; this keeps local runs working.
  required_version = "~> 1.14"

  # Exact provider pins (platform ADR-0016, ADR-0060, ADR-0201); .terraform.lock.hcl is committed.
  required_providers {
    alz = {
      source  = "Azure/alz"
      version = "0.22.1"
    }
    azapi = {
      source  = "Azure/azapi"
      version = "2.13.0"
    }
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "4.81.0"
    }
    modtm = {
      source  = "Azure/modtm"
      version = "0.4.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "3.9.1"
    }
    time = {
      source  = "hashicorp/time"
      version = "0.14.2"
    }
  }
}
