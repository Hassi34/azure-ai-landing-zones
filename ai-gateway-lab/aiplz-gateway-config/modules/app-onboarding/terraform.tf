terraform {
  required_version = ">= 1.11, < 2.0"

  # The fragment and the subscription are azapi resources (the subscription's keys never enter state); the product and
  # the key's role assignments azurerm; time the key's rotation clock (ADR-053). No network resource.
  # The key is read by an ephemeral listSecrets, which mock providers cannot mock: unit tests use the real azapi
  # provider with a made-up offline credential, and the read is deferred at plan (AI Citadel's access-contract tests).
  required_providers {
    azapi = {
      source  = "azure/azapi"
      version = "~> 2.14"
    }
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.15"
    }
    time = {
      source  = "hashicorp/time"
      version = "~> 0.14"
    }
  }
}
