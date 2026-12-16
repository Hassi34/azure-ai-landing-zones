terraform {
  required_version = ">= 1.11, < 2.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.15"
    }
    azuread = {
      source  = "hashicorp/azuread"
      version = "~> 3.10"
    }
    azuredevops = {
      source  = "microsoft/azuredevops"
      version = "~> 1.16"
    }
    time = {
      source  = "hashicorp/time"
      version = "~> 0.14"
    }
  }

  # Partial configuration (brief §5.2). The very first run uses a local backend through backend_override.tf
  # (copied from backend_override.tf.example, git-ignored); `terraform output -raw backend_hcl` then moves the
  # state into the account this configuration creates (README, guide step 2.3).
  backend "azurerm" {}
}
