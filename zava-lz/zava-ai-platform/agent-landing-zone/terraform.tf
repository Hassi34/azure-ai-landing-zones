terraform {
  # Pipelines run the CLI pinned in .terraform-version (1.16.x); this constraint keeps local runs working.
  required_version = "~> 1.14"

  # A reusable module declares ranges with the repository pins as floors; the consuming root pins exactly
  # and commits its lock file (platform ADR-0016, ADR-0060; ai-platform ADR-0150). The Azure Verified
  # Modules used here also need modtm and random, which every root already pins.
  required_providers {
    azapi = {
      source  = "Azure/azapi"
      version = ">= 2.13.0, < 3.0.0"
    }
    azurerm = {
      source  = "hashicorp/azurerm"
      version = ">= 4.81.0, < 5.0.0"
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
