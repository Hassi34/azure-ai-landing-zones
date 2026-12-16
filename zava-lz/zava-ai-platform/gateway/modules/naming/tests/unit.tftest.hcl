# Snapshot test: fixed inputs => fixed names. Every stack depends on these
# names to find what other stacks own, so a failure here is a breaking change.
# Zava names (platform ADR-0020, ADR-0058; ai-platform ADR-0100).
variables {
  workload               = "aigw"
  environment            = "dev"
  location               = "eastus2"
  subscription_id        = "00000000-0000-0000-0000-000000000000"
  foundry_instance_names = ["", "", "my-foundry"]
}

run "snapshot" {
  command = plan

  assert {
    condition = output.names == {
      resource_group          = "rg-aigw-dev-eus2-001"
      network_resource_group  = "rg-aigw-network-dev-eus2-001"
      state_resource_group    = "rg-tfstate-aigw-dev-eus2-001"
      pipeline_plan           = "id-aigw-plan-dev-eus2-001"
      pipeline_apply          = "id-aigw-apply-dev-eus2-001"
      gateway_app             = "app-aigw-dev"
      virtual_network         = "vnet-aigw-dev-eus2-001"
      route_table             = "rt-aigw-dev-eus2-001"
      route_table_apim        = "rt-aigw-dev-eus2-001-apim"
      subnet_apim             = "snet-aigw-dev-eus2-001-apim"
      subnet_pe               = "snet-aigw-dev-eus2-001-pe"
      subnet_logic_app        = "snet-aigw-dev-eus2-001-logic"
      subnet_agent            = "snet-aigw-dev-eus2-001-agent"
      subnet_ase              = "snet-aigw-dev-eus2-001-ase"
      subnet_cicd             = "snet-aigw-dev-eus2-001-cicd"
      app_service_environment = "ase-aigw-dev-eus2-${output.seed}"
      apim                    = "apim-aigw-dev-eus2-${output.seed}"
      key_vault               = "kv-aigw-dev-eus2-${output.seed}"
      cosmos                  = "cosmos-aigw-dev-eus2-${output.seed}"
      eventhub_namespace      = "evhns-aigw-dev-eus2-${output.seed}"
      log_analytics           = "log-aigw-trace-dev-eus2-001"
      uami_apim               = "id-aigw-dev-eus2-001-apim"
      uami_usage              = "id-aigw-dev-eus2-001-usage"
      redis                   = "redis-aigw-dev-eus2-${output.seed}"
      api_center              = "apic-aigw-dev-eus2-${output.seed}"
      language_service        = "lang-aigw-dev-eus2-${output.seed}"
      content_safety          = "cs-aigw-dev-eus2-${output.seed}"
      storage_logic           = "staigwdeveus2logic${output.seed}"
      logic_app               = "logic-aigw-dev-eus2-${output.seed}"
      logic_content_share     = "logic-content-${output.seed}"
      app_service_plan        = "asp-aigw-dev-eus2-001-logic"
      logic_app_code_artifact = "usage-ingestion-logicapp-${output.seed}"
    }
    error_message = "The naming contract changed: stacks would no longer find each other's resources."
  }
  assert {
    condition     = can(regex("^[0-9a-f]{4}$", output.seed)) && output.base == "aigw-dev-eus2-001" && output.region_code == "eus2"
    error_message = "The seed is the shared module's 4-character suffix; base is <workload>-<env>-<region>-<nnn>."
  }
  assert {
    condition     = output.foundry_account_names == ["aif-aigw-dev-eus2-${output.seed}", "aif-aigw-dev-eus2-${output.seed}-1", "my-foundry"] && output.foundry_prefix == "aif-aigw-dev-eus2-${output.seed}"
    error_message = "Foundry names must be aif-<workload>-<env>-<region>-<seed>[-<index>] unless an explicit name is given."
  }
}

run "private_dns_zones" {
  command = plan

  assert {
    condition     = length(output.private_dns_zones) == 13 && !contains(keys(output.private_dns_zones), "logic_app")
    error_message = "The 13 base zones don't include the optional Logic App zone."
  }
  assert {
    condition     = output.private_dns_optional_zones == { logic_app = "privatelink.azurewebsites.net" }
    error_message = "The Logic App private endpoint zone is the only optional zone."
  }
}

run "length_limits" {
  command = plan
  variables {
    workload    = "abcdefgh"
    environment = "canary"
    location    = "centralus"
  }
  assert {
    condition = alltrue([
      length(output.names.key_vault) <= 24,
      length(output.names.storage_logic) <= 24,
      can(regex("^[a-z0-9]+$", output.names.storage_logic)),
      length(output.names.apim) <= 50,
    ])
    error_message = "Key Vault, storage account and APIM names must fit their limits."
  }
}

run "prod_names_fit" {
  command = plan
  variables {
    environment = "prod"
  }
  assert {
    condition     = output.names.key_vault == "kv-aigw-prod-eus2-${output.seed}" && output.names.storage_logic == "staigwprodeus2logic${output.seed}" && output.names.gateway_app == "app-aigw-prod"
    error_message = "prod names must keep the full stem within the 24-character limits."
  }
}

run "seed_and_overrides" {
  command = plan
  variables {
    unique_seed    = "k3x9"
    name_overrides = { apim = "apim-custom", key_vault = "", redis = null }
  }
  assert {
    condition     = output.names.apim == "apim-custom" && output.names.key_vault == "kv-aigw-dev-eus2-k3x9" && output.names.redis == "redis-aigw-dev-eus2-k3x9"
    error_message = "unique_seed must replace the derived seed; non-empty overrides must win; empty / null overrides must be ignored."
  }
}

run "rejects_unknown_region" {
  command = plan
  variables {
    location = "swedencentral"
  }
  expect_failures = [var.location]
}
