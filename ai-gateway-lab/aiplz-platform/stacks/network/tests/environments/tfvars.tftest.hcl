# Plans this stack with a committed environments/<env>/<stack>.tfvars (mocked providers). Run by `make tfvars-check`:
#   terraform test -test-directory=tests/environments -var-file=../../environments/<env>/<stack>.tfvars -var environment=<env>
# Only values that are not in the tfvars are set here (test-file variables would override the var file).

mock_provider "azurerm" {
  override_during = plan
}

variables {
  subscription_id             = "00000000-0000-0000-0000-000000000002"
  tenant_id                   = "00000000-0000-0000-0000-000000000001"
  gateway_config_principal_id = "00000000-0000-0000-0000-00000000000a"
}

run "plan_with_committed_tfvars" {
  command = plan

  assert {
    condition     = cidrhost(var.environment_address_block, 0) == cidrhost(var.address_space, 0)
    error_message = "The hub /22 must be the first block of the environment's /20 (ADR-019)."
  }
}
