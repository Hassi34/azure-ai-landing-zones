# Plans this stack with a committed environments/shared/governance.tfvars (mocked providers). Run by `make tfvars-check`:
#   terraform test -test-directory=tests/environments -var-file=../../environments/shared/governance.tfvars
# Only values that are not in the tfvars are set here (test-file variables would override the var file).

mock_provider "azurerm" {
  override_during = plan
}

variables {
  subscription_id = "00000000-0000-0000-0000-000000000002"
  tenant_id       = "00000000-0000-0000-0000-000000000001"
}

run "plan_with_committed_tfvars" {
  command = plan
}
