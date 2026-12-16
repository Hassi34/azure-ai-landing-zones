# Remote state in vending's own storage account (bootstrap: rg-tfstate-vending-eus2-001), container
# canary or prod, key terraform.tfstate. The pipeline passes the values from vg-vending-<env>
# (platform ADR-0092, ADR-0117).
terraform {
  backend "azurerm" {}
}
