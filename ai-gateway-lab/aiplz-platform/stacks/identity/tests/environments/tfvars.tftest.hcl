# Plans this stack with a committed environments/<env>/<stack>.tfvars (mocked providers). Run by `make tfvars-check`:
#   terraform test -test-directory=tests/environments -var-file=../../environments/<env>/<stack>.tfvars -var environment=<env>
# Only values that are not in the tfvars are set here (test-file variables would override the var file).

mock_provider "azuread" {
  override_during = plan

  mock_data "azuread_client_config" {
    defaults = {
      object_id = "00000000-0000-0000-0000-0000000000a1"
      tenant_id = "00000000-0000-0000-0000-000000000001"
    }
  }
}

variables {
  subscription_id = "00000000-0000-0000-0000-000000000002"
  tenant_id       = "00000000-0000-0000-0000-000000000001"
}

run "plan_with_committed_tfvars" {
  command = plan
}
