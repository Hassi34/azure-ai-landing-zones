# State: platform state account, container `<env>` (bootstrap output `state_backends["platform-<env>"]`),
# key `connectivity.tfstate` (platform ADR-0200). Settings come from the pipeline's -backend-config.
terraform {
  backend "azurerm" {}
}
