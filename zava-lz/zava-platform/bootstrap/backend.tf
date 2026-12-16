# Remote state in bootstrap's own storage account (Entra ID auth only).
# Phase 1 first run uses a local backend via backend_override.tf (see README), then migrates here with
# `terraform init -migrate-state -backend-config=bootstrap.backend.hcl`.
terraform {
  backend "azurerm" {}
}
