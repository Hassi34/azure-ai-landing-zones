# State account, container and identities come from subscription vending (platform ADR-0085); the pipeline
# passes them as -backend-config from the environment's variable group vg-portal-<env>, key infra.tfstate.
terraform {
  backend "azurerm" {}
}
