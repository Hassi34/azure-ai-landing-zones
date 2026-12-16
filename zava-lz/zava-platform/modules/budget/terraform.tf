terraform {
  required_version = "~> 1.14"

  # Shared modules declare a floor at the repository pins and accept the same major version; roots pin
  # exactly and commit their lock files (platform ADR-0016, ADR-0255).
  required_providers {
    azapi = {
      source  = "Azure/azapi"
      version = ">= 2.13.0, < 3.0.0"
    }
    time = {
      source  = "hashicorp/time"
      version = ">= 0.14.2, < 1.0.0"
    }
  }
}
