# Pure module: no providers. Values are the ones the lab guide shows (data.py, ADR-020).

variables {
  subscription_id = "00000000-0000-0000-0000-000000000001"
}

run "derived_suffix_is_stable_and_valid" {
  command = plan

  assert {
    condition     = can(regex("^[0-9a-f]{5}$", output.suffix))
    error_message = "the derived suffix must be 5 lowercase hex characters"
  }

  assert {
    condition     = output.suffix == substr(sha256("00000000-0000-0000-0000-000000000001/aiplz"), 0, 5)
    error_message = "the suffix must be derived from the subscription ID only"
  }

  assert {
    condition     = output.platform == null && output.landing_zone == null && output.agents == {} && output.pipelines == null
    error_message = "without an environment only shared names are returned"
  }
}

run "platform_names_dev" {
  command = plan

  variables {
    environment = "dev"
    suffix      = "abc12"
  }

  assert {
    condition     = output.platform.apim == "apim-aiplz-dev-eus2-abc12" && output.platform.foundry_account == "aif-aiplz-dev-eus2-abc12"
    error_message = "globally unique names carry the suffix"
  }

  assert {
    condition     = output.platform.hub_virtual_network == "vnet-aiplz-hub-dev-eus2" && output.platform.resource_groups.gateway == "rg-aiplz-gw-dev-eus2"
    error_message = "regional names follow <type>-<workload>-<env>-<region>"
  }

  assert {
    condition     = output.platform.gateway_audience == "api://app-aigw-dev" && output.platform.apim_private_endpoint == "pe-apim-aiplz-dev"
    error_message = "audience and private endpoint names are fixed by the design"
  }

  assert {
    condition     = output.platform.hub_dns_link == "link-vnet-aiplz-hub-dev"
    error_message = "the hub's private DNS zone links follow link-vnet-<vnet>"
  }

  assert {
    condition = (
      output.platform.deid_service == "deid-aiplz-dev-eus2" && output.platform.deid_private_endpoint == "pe-deid-aiplz-dev" &&
      output.platform.application_security_groups.deid_private_endpoint == "asg-aiplz-deid-pe-dev-eus2" &&
      can(regex("^[a-zA-Z0-9-]{3,24}$", output.platform.deid_service))
    )
    error_message = "the optional de-identification service follows the pattern and its ARM name rule (3-24 letters, digits, hyphens)"
  }

  assert {
    condition     = output.shared.state_storage_account == "staiplztfabc12" && length(output.shared.state_storage_account) <= 24
    error_message = "state account name must be valid"
  }

  assert {
    condition = (
      output.platform.usage_pipeline.event_hubs_namespace == "evhns-aiplz-dev-eus2-abc12" &&
      output.platform.usage_pipeline.event_hub == "aiplz-usage" &&
      output.platform.usage_pipeline.function_app == "func-aiplz-usage-dev-eus2-abc12" &&
      output.platform.usage_pipeline.table == "AiplzUsage_CL" && output.platform.usage_pipeline.stream == "Custom-AiplzUsage" &&
      output.platform.application_security_groups.eventhub_private_endpoint == "asg-aiplz-evh-pe-dev-eus2" &&
      output.platform.subnets.functions == "snet-func" && output.platform.network_security_groups.functions == "nsg-aiplz-func-dev-eus2" &&
      output.optional_private_dns_zones.event_hubs == "privatelink.servicebus.windows.net"
    )
    error_message = "the optional usage pipeline follows the pattern (ADR-051)"
  }

  assert {
    # The longest case: prod with a 6-character suffix still fits every limit of the usage pipeline's unique names.
    condition = (
      length("evhns-aiplz-prod-eus2-abcdef") <= 50 && can(regex("^[a-zA-Z][a-zA-Z0-9-]{4,48}[a-zA-Z0-9]$", output.platform.usage_pipeline.event_hubs_namespace)) &&
      length("func-aiplz-usage-prod-eus2-abcde") <= 32 && length("staiplzfnprodabcdef") <= 24 &&
      can(regex("^[a-z0-9]{3,24}$", output.platform.usage_pipeline.storage_account))
    )
    error_message = "Event Hubs namespace (6-50), function app (32 with a 5-character suffix: the whole name is its host ID) and storage (3-24) names fit"
  }
}

run "landing_zone_agent_and_pipeline_names_prod" {
  command = plan

  variables {
    environment   = "prod"
    suffix        = "abc12"
    workload_code = "sta"
    agent_codes   = ["asst", "fdry"]
  }

  assert {
    condition = (
      output.agents["asst"].container_app == "ca-agent-sta-asst-prod" && output.agents["asst"].test_job == "caj-agent-sta-asst-test-prod" &&
      output.agents["asst"].identity == "id-agent-sta-asst-prod-eus2" && output.agents["fdry"].foundry_project == "proj-agent-sta-fdry-prod"
    )
    error_message = "each agent's names carry the workload code and its agent code (ADR-052)"
  }

  assert {
    condition     = !can(output.landing_zone.container_app) && !can(output.landing_zone.app_identity) && output.landing_zone.probe_identity == "id-agent-sta-probe-prod-eus2"
    error_message = "the landing zone has no app of its own: apps and identities are per agent; the probe identity is the landing zone's"
  }

  assert {
    condition     = output.landing_zone.container_registry == "cragentstaabc12" && output.landing_zone.shared_resource_group == "rg-agent-sta-shared-eus2"
    error_message = "the shared registry is per workload, not per environment or agent"
  }

  assert {
    condition     = output.landing_zone.network_security_group_private_endpoints == "nsg-agent-sta-pe-prod-eus2" && output.landing_zone.container_app_env_infrastructure_resource_group == "rg-agent-sta-cae-prod-eus2"
    error_message = "the agent template's second NSG and the Container Apps infrastructure resource group follow the pattern"
  }

  assert {
    condition = (
      output.landing_zone.foundry_account == "aif-agent-sta-prod-eus2-abc12" &&
      output.landing_zone.foundry_gateway_connection == "aiplz-gateway" &&
      output.landing_zone.foundry_cosmos == "cosmos-agent-sta-prod-abc12" && output.landing_zone.foundry_search == "srch-agent-sta-prod-abc12" &&
      output.landing_zone.foundry_storage == "stagentstaprodabc12"
    )
    error_message = "the landing zone's optional Foundry resource, gateway connection and standard-setup stores (ADR-050), once per landing zone"
  }

  assert {
    # The longest case: a 6-character workload code and suffix in prod still fit Storage's 24 and Cosmos DB's 44 characters.
    condition     = length("stagent${"abcdef"}prod${"abcdef"}") <= 24 && can(regex("^[a-z0-9]{3,24}$", output.landing_zone.foundry_storage)) && length(output.landing_zone.foundry_cosmos) <= 44
    error_message = "Storage and Cosmos DB names stay within their limits"
  }

  assert {
    # ADR-053: the landing zone's Key Vault (3-24 characters, globally unique), its private endpoint and the hub zone.
    condition = (
      output.landing_zone.key_vault == "kvagentstaprodabc12" && output.landing_zone.key_vault_private_endpoint == "pe-kv-agent-sta-prod" &&
      length("kvagent${"abcdef"}prod${"abcdef"}") <= 24 && can(regex("^[a-z][a-z0-9]{2,23}$", output.landing_zone.key_vault)) &&
      output.private_dns_zones.key_vault == "privatelink.vaultcore.azure.net"
    )
    error_message = "the landing zone's Key Vault, its private endpoint and the Key Vault zone follow the pattern (ADR-053)"
  }

  assert {
    condition = (
      output.gateway_access.product_prefix == "aiplz-" && output.gateway_access.subscription_prefix == "aiplz-" &&
      output.gateway_access.gateway_key_name_prefix == "aiplz-gateway-key-" && output.gateway_access.key_header == "api-key"
    )
    error_message = "per-agent gateway access names: product and subscription aiplz-<agent>, secret aiplz-gateway-key-<agent>, header api-key (ADR-053)"
  }

  assert {
    condition     = output.pipelines["gwcfg"].apply_identity == "id-aiplz-gwcfg-apply-prod" && output.pipelines["gwcfg"].apply_service_connection == "sc-aiplz-gateway-config-prod-apply"
    error_message = "gateway-config identity and connection names follow PIPELINE_IDS"
  }

  assert {
    condition     = output.pipelines["agent-sta"].plan_service_connection == "sc-agent-staff-assistant-prod-plan" && output.pipelines["agent-sta"].environment == "agent-staff-assistant-prod"
    error_message = "the workload's connection and environment names follow its repository name"
  }
}

run "the_longest_agent_names_fit" {
  command = plan

  variables {
    environment   = "prod"
    suffix        = "abc12"
    workload_code = "sta"
    agent_codes   = ["abcdefgh"]
  }

  assert {
    condition = (
      output.agents["abcdefgh"].test_job == "caj-agent-sta-abcdefgh-test-prod" && length(output.agents["abcdefgh"].test_job) == 32 &&
      can(regex("^[a-z][a-z0-9-]{0,30}[a-z0-9]$", output.agents["abcdefgh"].container_app))
    )
    error_message = "an 8-character agent code of a 3-character workload fills a Container Apps job name exactly (32 characters)"
  }
}

run "rejects_agent_names_over_32_characters" {
  command = plan

  variables {
    environment   = "dev"
    workload_code = "abcdef"
    agent_codes   = ["abcdef"]
  }

  expect_failures = [var.agent_codes]
}

run "rejects_the_probe_agent_code" {
  command = plan

  variables {
    environment   = "dev"
    workload_code = "sta"
    agent_codes   = ["probe"]
  }

  expect_failures = [var.agent_codes]
}

run "rejects_duplicate_agent_codes" {
  command = plan

  variables {
    environment   = "dev"
    workload_code = "sta"
    agent_codes   = ["asst", "asst"]
  }

  expect_failures = [var.agent_codes]
}

run "rejects_agent_codes_without_a_workload" {
  command = plan

  variables {
    environment = "dev"
    agent_codes = ["asst"]
  }

  expect_failures = [var.agent_codes]
}

run "rejects_unknown_environment" {
  command = plan

  variables {
    environment = "test"
  }

  expect_failures = [var.environment]
}
