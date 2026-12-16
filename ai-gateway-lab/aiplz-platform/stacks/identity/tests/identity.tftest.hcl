# stacks/identity: the gateway app's names (mocked, plan only).
#   terraform init -backend=false && terraform test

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
  environment     = "dev"
}

run "dev_gateway_app" {
  command = plan

  assert {
    condition     = module.gateway_app.display_name == "app-aigw-dev" && output.gateway_audience == "api://app-aigw-dev"
    error_message = "app-aigw-dev with audience api://app-aigw-dev (data.py ENTRA_APPS)."
  }
}

run "prod_gateway_app" {
  command = plan

  variables {
    environment = "prod"
  }

  assert {
    condition     = module.gateway_app.display_name == "app-aigw-prod" && output.gateway_audience == "api://app-aigw-prod"
    error_message = "app-aigw-prod with audience api://app-aigw-prod."
  }
}
