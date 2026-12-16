# Backend settings come from the pipeline (-backend-config): the state account vending created for
# this landing zone, container = environment, key = <stack>.tfstate (access contracts:
# access-contracts/<use-case>.tfstate). Zava platform ADR-0012, ADR-0085.
terraform {
  backend "azurerm" {}
}
