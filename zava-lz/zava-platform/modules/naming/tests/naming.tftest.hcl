run "environment_specific_names" {
  command = plan

  variables {
    workload    = "aigw"
    environment = "prod"
    location    = "eastus2"
    unique_seed = "00000000-0000-0000-0000-000000000000"
  }

  assert {
    condition     = output.names.resource_group == "rg-aigw-prod-eus2-001"
    error_message = "unexpected resource group name: ${output.names.resource_group}"
  }

  assert {
    condition     = length(output.storage_account) <= 24 && can(regex("^staigwprodeus2[0-9a-f]{4}$", output.storage_account))
    error_message = "unexpected storage account name: ${output.storage_account}"
  }
}

run "single_purpose_names_have_no_environment" {
  command = plan

  variables {
    workload = "tfstate-platform"
    location = "eastus2"
  }

  assert {
    condition     = output.names.resource_group == "rg-tfstate-platform-eus2-001"
    error_message = "unexpected resource group name: ${output.names.resource_group}"
  }
}

run "storage_names_never_exceed_24_characters" {
  command = plan

  variables {
    workload    = "a-very-long-workload-name"
    environment = "canary"
    location    = "centralus"
  }

  assert {
    condition     = length(output.storage_account) == 24 && length(output.key_vault) <= 24
    error_message = "globally unique names exceed limits"
  }
}

run "rejects_unknown_region" {
  command = plan

  variables {
    workload = "hub"
    location = "westeurope"
  }

  expect_failures = [var.location]
}
