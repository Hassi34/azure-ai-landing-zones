terraform {
  # Pipelines run the CLI pinned in /.terraform-version (1.16.x); this constraint keeps local runs working.
  required_version = "~> 1.14"

  # A root pins exactly and commits .terraform.lock.hcl (platform ADR-0016, ADR-0060). modtm, random and
  # time are needed by the Azure Verified Modules inside zava-platform/modules/subnet-baseline.
  required_providers {
    azapi = {
      source  = "Azure/azapi"
      version = "2.13.0"
    }
    azuread = {
      source  = "hashicorp/azuread"
      version = "3.10.0"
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
