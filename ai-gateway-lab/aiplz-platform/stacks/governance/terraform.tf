terraform {
  required_version = ">= 1.11, < 2.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.15"
    }
  }

  # Partial backend (brief §5.2): key shared/governance.tfstate in tfstate-platform, passed with -backend-config.
  backend "azurerm" {}
}
