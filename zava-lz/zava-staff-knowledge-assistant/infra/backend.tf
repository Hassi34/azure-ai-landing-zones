# State account, container and identities come from subscription vending (platform ADR-0085, ADR-0254):
# sttfska<env>eus2<sfx> / container <env> in rg-tfstate-ska-<env>-eus2-001. The pipeline passes them as
# -backend-config from the variable group vg-ska-<env>; the key is infra.tfstate (ska ADR-0100).
terraform {
  backend "azurerm" {}
}
