terraform {
  required_version = ">= 1.11, < 2.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.15"
    }
    # Required by the template's optional Foundry project (aiplz-platform modules/agent-landing-zone, ADR-050).
    azapi = {
      source  = "azure/azapi"
      version = "~> 2.14"
    }
  }

  # Partial configuration: pipelines pass tenant, subscription, resource group, account, container (tfstate-agent-sta),
  # key (<env>/infra.tfstate), use_azuread_auth and use_oidc with -backend-config (brief 5.2).
  backend "azurerm" {}
}
