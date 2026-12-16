# State account, container and identities come from subscription vending (platform ADR-0085); the pipeline
# passes them as -backend-config from the landing zone's variable group (vg-ska-<env>).
terraform {
  backend "azurerm" {}
}
