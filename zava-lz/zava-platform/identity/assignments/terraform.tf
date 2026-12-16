terraform {
  required_version = "~> 1.14"

  required_providers {
    azuread = {
      source  = "hashicorp/azuread"
      version = "3.10.0"
    }
  }

  # Identity state account, container `prod`, key `assignments.tfstate` (platform ADR-0112).
  backend "azurerm" {}
}

# Run locally by an administrator (Cloud Application Administrator, Privileged Role Administrator or
# Global Administrator) with their own Azure CLI sign-in — never by a pipeline identity.
provider "azuread" {
  tenant_id = var.tenant_id
}
