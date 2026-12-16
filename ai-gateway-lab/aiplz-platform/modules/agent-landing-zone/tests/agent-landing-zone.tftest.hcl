# modules/agent-landing-zone: names (against modules/naming), network rules, per-agent identities and roles, several
# agents in one landing zone (ADR-052), the Key Vault (ADR-053), the telemetry contract, Foundry agents (basic and
# standard setup, ADR-050), toggles, validation.
#   terraform init -backend=false && terraform test

mock_provider "azapi" {
  override_during = plan
}

mock_provider "azurerm" {
  override_during = plan

  mock_data "azurerm_client_config" {
    defaults = {
      subscription_id = "00000000-0000-0000-0000-000000000002"
      tenant_id       = "00000000-0000-0000-0000-000000000001"
    }
  }
}

variables {
  workload_code                 = "sta"
  agents                        = { staff-assistant = { kind = "container", code = "asst" } }
  environment                   = "dev"
  location                      = "eastus2"
  subscription_id               = "00000000-0000-0000-0000-000000000002"
  resource_group_name           = "rg-agent-sta-dev-eus2"
  address_space                 = "10.60.4.0/22"
  subnet_container_apps_cidr    = "10.60.4.0/26"
  subnet_private_endpoints_cidr = "10.60.4.64/27"
  gateway_subnet_cidr           = "10.60.0.64/26"
  registry_id                   = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-agent-sta-shared-eus2/providers/Microsoft.ContainerRegistry/registries/cragentstaabc12"
  gateway_config_principal_id   = "00000000-0000-0000-0000-00000000000a"
  runtime_enabled               = true
  tags                          = { owner = "grp-agent-sta-devs", env = "dev" }
  application_insights = {
    id                = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Insights/components/appi-aiplz-dev-eus2"
    connection_string = "InstrumentationKey=00000000-0000-0000-0000-00000000000b;IngestionEndpoint=https://eastus2-3.in.applicationinsights.azure.com/"
  }
}

# The naming contract: the module computes its names itself (it may not call modules/naming), so they are compared
# with modules/naming here.
run "naming_contract" {
  command = plan

  module {
    source = "../naming"
  }

  variables {
    subscription_id = "00000000-0000-0000-0000-000000000002"
    environment     = "dev"
    workload_code   = "sta"
    agent_codes     = ["asst", "fdry"]
  }
}

run "names_match_the_naming_module" {
  command = plan

  variables {
    agents = {
      staff-assistant         = { kind = "container", code = "asst" }
      staff-assistant-foundry = { kind = "foundry", code = "fdry", models = ["gpt-5-mini"] }
    }
    foundry = {}
  }

  assert {
    condition = (
      azurerm_virtual_network.this.name == run.naming_contract.landing_zone.virtual_network &&
      azurerm_subnet.container_apps.name == run.naming_contract.landing_zone.subnets.container_apps &&
      azurerm_subnet.private_endpoints.name == run.naming_contract.landing_zone.subnets.private_endpoints &&
      azurerm_network_security_group.container_apps.name == run.naming_contract.landing_zone.network_security_group &&
      azurerm_network_security_group.private_endpoints.name == run.naming_contract.landing_zone.network_security_group_private_endpoints &&
      azurerm_log_analytics_workspace.this.name == run.naming_contract.landing_zone.log_analytics_workspace &&
      azurerm_container_app_environment.this[0].name == run.naming_contract.landing_zone.container_app_env &&
      azurerm_container_app_environment.this[0].infrastructure_resource_group_name == run.naming_contract.landing_zone.container_app_env_infrastructure_resource_group &&
      azurerm_user_assigned_identity.probe.name == run.naming_contract.landing_zone.probe_identity &&
      azurerm_cognitive_account.foundry[0].name == run.naming_contract.landing_zone.foundry_account &&
      local.names.foundry_gateway_connection == run.naming_contract.landing_zone.foundry_gateway_connection &&
      local.names.foundry_cosmos == run.naming_contract.landing_zone.foundry_cosmos &&
      local.names.foundry_storage == run.naming_contract.landing_zone.foundry_storage &&
      local.names.foundry_search == run.naming_contract.landing_zone.foundry_search &&
      azurerm_key_vault.this.name == run.naming_contract.landing_zone.key_vault &&
      azurerm_private_endpoint.key_vault.name == run.naming_contract.landing_zone.key_vault_private_endpoint &&
      local.gateway_key_name_prefix == run.naming_contract.gateway_access.gateway_key_name_prefix
    )
    error_message = "Every landing-zone name must equal modules/naming's landing_zone output."
  }

  assert {
    condition = (
      azurerm_user_assigned_identity.agent["staff-assistant"].name == run.naming_contract.agents["asst"].identity &&
      output.agents["staff-assistant"].container.container_app_name == run.naming_contract.agents["asst"].container_app &&
      output.agents["staff-assistant"].container.test_job_name == run.naming_contract.agents["asst"].test_job &&
      azapi_resource.foundry_project["staff-assistant-foundry"].name == run.naming_contract.agents["fdry"].foundry_project
    )
    error_message = "Every per-agent name must equal modules/naming's agents output for the agent's code (ADR-052)."
  }

  assert {
    condition = (
      azurerm_virtual_network.this.name == "vnet-agent-sta-dev-eus2" && azurerm_user_assigned_identity.probe.name == "id-agent-sta-probe-dev-eus2" &&
      azurerm_user_assigned_identity.agent["staff-assistant"].name == "id-agent-sta-asst-dev-eus2" &&
      output.agents["staff-assistant"].container.container_app_name == "ca-agent-sta-asst-dev" &&
      output.agents["staff-assistant"].container.test_job_name == "caj-agent-sta-asst-test-dev"
    )
    error_message = "Names follow the guide (07 · Agent landing zone): the landing zone carries the workload code, each agent its own code too."
  }
}

run "network_follows_the_design" {
  command = plan

  assert {
    condition = (
      one(azurerm_subnet.container_apps.delegation).service_delegation[0].name == "Microsoft.App/environments" &&
      azurerm_subnet.container_apps.default_outbound_access_enabled == true &&
      azurerm_subnet.private_endpoints.default_outbound_access_enabled == false &&
      azurerm_subnet.private_endpoints.private_endpoint_network_policies == "Enabled"
    )
    error_message = "snet-aca is delegated with default outbound on (service tags, no NAT); snet-pe is private with network policies on."
  }

  assert {
    condition = (
      azurerm_network_security_rule.this["AllowGatewayPrivateEndpointHttpsOutbound"].destination_address_prefix == "10.60.0.64/26" &&
      azurerm_network_security_rule.this["AllowGatewayPrivateEndpointHttpsOutbound"].priority == 100 &&
      azurerm_network_security_rule.this["DenyInternetOutbound"].priority == 4000 &&
      azurerm_network_security_rule.this["DenyInternetOutbound"].access == "Deny" &&
      azurerm_network_security_rule.this["AllowStorageRegionHttpsOutbound"].destination_address_prefix == "Storage.EastUS2" &&
      azurerm_network_security_rule.this["AllowAzureLoadBalancerInbound"].destination_port_range == "30000-32767"
    )
    error_message = "nsg-aca: gateway subnet on 443 is the only data path, regional Storage tag, load balancer probes in, Internet denied at 4000."
  }

  assert {
    condition = toset([for k, r in azurerm_network_security_rule.this : r.destination_address_prefix if r.direction == "Outbound" && r.access == "Allow" && r.destination_port_range == "443"]) == toset([
      "10.60.0.64/26", "10.60.4.64/27", "AzureActiveDirectory", "AzureContainerRegistry", "Storage.EastUS2", "MicrosoftContainerRegistry", "AzureFrontDoor.FirstParty", "AzureMonitor",
    ])
    error_message = "Outbound 443 goes only to the gateway subnet, the landing zone's own snet-pe (its Key Vault, ADR-053) and the Microsoft service tags Container Apps needs."
  }

  assert {
    condition = (
      azurerm_role_assignment.agent_acr_pull["staff-assistant"].role_definition_name == "AcrPull" &&
      azurerm_role_assignment.agent_acr_pull["staff-assistant"].scope == var.registry_id &&
      azurerm_role_assignment.gateway_config_network_contributor.role_definition_name == "Network Contributor" &&
      azurerm_role_assignment.gateway_config_network_contributor.principal_id == var.gateway_config_principal_id &&
      azurerm_role_assignment.agent_telemetry["staff-assistant"].role_definition_name == "Monitoring Metrics Publisher" &&
      length(azurerm_role_assignment.agent_acr_pull) == 1 && length(azurerm_role_assignment.agent_telemetry) == 1
    )
    error_message = "The role assignments of the design: AcrPull per container agent, Network Contributor for gateway-config once (ADR-026), Monitoring Metrics Publisher per container agent on App Insights (ADR-049)."
  }

  assert {
    condition = (
      azurerm_container_app_environment.this[0].internal_load_balancer_enabled &&
      azurerm_container_app_environment.this[0].logs_destination == "log-analytics" &&
      one(azurerm_container_app_environment.this[0].workload_profile).workload_profile_type == "Consumption"
    )
    error_message = "The environment is internal, workload-profile (Consumption) and logs to its own workspace (azurerm v5 needs logs_destination)."
  }

  assert {
    condition = (
      azurerm_virtual_network.this.tags["workload"] == "agent-sta" && azurerm_virtual_network.this.tags["owner"] == "grp-agent-sta-devs" &&
      !contains(keys(azurerm_virtual_network.this.tags), "agent") &&
      azurerm_user_assigned_identity.agent["staff-assistant"].tags["agent"] == "staff-assistant"
    )
    error_message = "Caller tags are kept and the workload tag is added; per-agent resources name their agent."
  }
}

# The landing zone's Key Vault (ADR-053): private only, RBAC, purge protection; its endpoint in snet-pe without a DNS zone
# group (the attachment writes the record in the hub's zone); no role here, and each container agent learns where its
# key will be.
run "key_vault_is_private_and_holds_the_gateway_keys" {
  command = plan

  override_resource {
    target          = azurerm_key_vault.this
    values          = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.KeyVault/vaults/kvagentstadevfb65f", vault_uri = "https://kvagentstadevfb65f.vault.azure.net/" }
    override_during = plan
  }

  variables {
    agents = {
      staff-assistant = { kind = "container", code = "asst" }
      leave-planner   = { kind = "container", code = "leave" }
    }
  }

  assert {
    condition = (
      azurerm_key_vault.this.name == "kvagentstadev${local.suffix}" && azurerm_key_vault.this.rbac_authorization_enabled &&
      azurerm_key_vault.this.public_network_access_enabled == false && azurerm_key_vault.this.purge_protection_enabled &&
      azurerm_key_vault.this.soft_delete_retention_days == 7 && azurerm_key_vault.this.sku_name == "standard" &&
      one(azurerm_key_vault.this.network_acls).default_action == "Deny" && one(azurerm_key_vault.this.network_acls).bypass == "None" &&
      azurerm_key_vault.this.tenant_id == "00000000-0000-0000-0000-000000000001"
    )
    error_message = "One Key Vault per landing zone: RBAC authorization, public network access off, network ACLs Deny with no bypass, purge protection, soft delete 7 days."
  }
  assert {
    condition = (
      azurerm_private_endpoint.key_vault.name == "pe-kv-agent-sta-dev" && azurerm_private_endpoint.key_vault.custom_network_interface_name == "pe-kv-agent-sta-dev-nic" &&
      one(one(azurerm_private_endpoint.key_vault.private_service_connection).subresource_names) == "vault" &&
      !one(azurerm_private_endpoint.key_vault.private_service_connection).is_manual_connection &&
      length(azurerm_private_endpoint.key_vault.private_dns_zone_group) == 0
    )
    error_message = "The vault's private endpoint sits in snet-pe (subresource vault) and has no DNS zone group: the attachment writes the record into the hub's zone."
  }
  assert {
    condition = (
      azurerm_network_security_rule.this["AllowWorkloadPrivateEndpointsOutbound"].destination_address_prefix == "10.60.4.64/27" &&
      azurerm_network_security_rule.this["AllowWorkloadPrivateEndpointsOutbound"].destination_port_range == "443" &&
      azurerm_network_security_rule.this["AllowContainerAppsHttpsInbound"].source_address_prefix == "10.60.4.0/26"
    )
    error_message = "The agents reach the vault's private endpoint on 443: out of snet-aca, into snet-pe."
  }
  assert {
    condition     = length([for r in azurerm_role_assignment.agent_acr_pull : r if strcontains(r.scope, "Microsoft.KeyVault")]) == 0 && length([for r in azurerm_role_assignment.agent_telemetry : r if strcontains(r.scope, "Microsoft.KeyVault")]) == 0
    error_message = "The module grants nothing on the vault: gateway-config's rights come from the bootstrap and each agent's from its onboarding state."
  }
  assert {
    condition = (
      output.agents["leave-planner"].container.gateway_key_secret_uri == "https://kvagentstadevfb65f.vault.azure.net/secrets/aiplz-gateway-key-leave-planner" &&
      output.agents["staff-assistant"].container.gateway_key_secret_uri == "https://kvagentstadevfb65f.vault.azure.net/secrets/aiplz-gateway-key-staff-assistant" &&
      output.key_vault.name == azurerm_key_vault.this.name && output.key_vault.private_endpoint_name == "pe-kv-agent-sta-dev"
    )
    error_message = "Each container agent's output names the versionless URI of its gateway key (GATEWAY_KEY_SECRET_URI)."
  }
}

# The telemetry contract (ADR-049): every agent is traced to the platform App Insights by default, without content.
run "telemetry_contract" {
  command = plan

  assert {
    condition = (
      azurerm_role_assignment.agent_telemetry["staff-assistant"].scope == var.application_insights.id &&
      azurerm_role_assignment.agent_telemetry["staff-assistant"].role_definition_name == "Monitoring Metrics Publisher" &&
      azurerm_role_assignment.agent_telemetry["staff-assistant"].principal_type == "ServicePrincipal"
    )
    error_message = "Each container agent's identity publishes telemetry to the platform App Insights with Entra auth (Monitoring Metrics Publisher)."
  }
  assert {
    condition = jsonencode(nonsensitive(output.telemetry_env)) == jsonencode({
      APPLICATIONINSIGHTS_CONNECTION_STRING = var.application_insights.connection_string
      ENABLE_INSTRUMENTATION                = "true"
      ENABLE_SENSITIVE_DATA                 = "false"
      OTEL_RESOURCE_ATTRIBUTES              = "deployment.environment=dev,service.namespace=agent-sta"
    })
    error_message = "telemetry_env: the platform connection string, instrumentation on, sensitive data off, environment and landing zone as resource attributes; OTEL_SERVICE_NAME is the app's."
  }
  assert {
    condition     = !contains(keys(nonsensitive(output.telemetry_env)), "OTEL_SERVICE_NAME")
    error_message = "Each container names its own service."
  }
}

run "telemetry_role_stays_while_the_runtime_is_off" {
  command = plan

  variables {
    runtime_enabled = false
    environment     = "prod"
  }

  assert {
    condition     = azurerm_role_assignment.agent_telemetry["staff-assistant"].role_definition_name == "Monitoring Metrics Publisher" && nonsensitive(output.telemetry_env)["OTEL_RESOURCE_ATTRIBUTES"] == "deployment.environment=prod,service.namespace=agent-sta"
    error_message = "The identity outlives the runtime, so its telemetry role does too; the environment follows the input."
  }
}

run "application_insights_must_be_a_component" {
  command = plan

  variables {
    application_insights = {
      id                = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.OperationalInsights/workspaces/log-aiplz-dev-eus2"
      connection_string = "InstrumentationKey=00000000-0000-0000-0000-00000000000b"
    }
  }

  expect_failures = [var.application_insights]
}

run "runtime_off_keeps_network_and_identities" {
  command = plan

  variables {
    runtime_enabled = false
  }

  assert {
    condition     = length(azurerm_container_app_environment.this) == 0 && output.container_app_environment_id == null && output.container_app_environment_default_domain == null
    error_message = "runtime_enabled = false removes the environment and its outputs are null."
  }

  assert {
    condition     = azurerm_virtual_network.this.name != "" && azurerm_user_assigned_identity.agent["staff-assistant"].name != "" && azurerm_log_analytics_workspace.this.name != ""
    error_message = "VNet, identities and workspace stay while the runtime is off."
  }
}

# ---------------------------------------------------------------------------------------------- several agents (ADR-052)
# One landing zone per workload: two container agents and a Foundry agent share one VNet, one Container Apps environment,
# one workspace, one probe identity and one Foundry resource; each agent keeps its own gateway identity and roles.
run "two_container_agents_and_a_foundry_agent_share_one_landing_zone" {
  command = plan

  variables {
    agents = {
      staff-assistant = { kind = "container", code = "asst" }
      leave-planner   = { kind = "container", code = "leave" }
      policy-helper   = { kind = "foundry", code = "help", models = ["gpt-5-mini"] }
    }
    foundry = {
      allowed_ip_ranges = ["203.0.113.7/32"]
    }
  }

  assert {
    condition = (
      azurerm_virtual_network.this.name == "vnet-agent-sta-dev-eus2" && length(azurerm_container_app_environment.this) == 1 &&
      azurerm_user_assigned_identity.probe.name == "id-agent-sta-probe-dev-eus2" &&
      length(azurerm_cognitive_account.foundry) == 1 && azurerm_cognitive_account.foundry[0].name == local.names.foundry_account
    )
    error_message = "Landing-zone resources exist once whatever the number of agents: VNet, Container Apps environment, probe identity, Foundry resource."
  }
  assert {
    condition = (
      toset(keys(azurerm_user_assigned_identity.agent)) == toset(["staff-assistant", "leave-planner"]) &&
      azurerm_user_assigned_identity.agent["leave-planner"].name == "id-agent-sta-leave-dev-eus2" &&
      toset(keys(azurerm_role_assignment.agent_acr_pull)) == toset(["staff-assistant", "leave-planner"]) &&
      toset(keys(azurerm_role_assignment.agent_telemetry)) == toset(["staff-assistant", "leave-planner"]) &&
      azurerm_role_assignment.gateway_config_network_contributor.principal_id == var.gateway_config_principal_id
    )
    error_message = "Each container agent has its own identity, AcrPull and Monitoring Metrics Publisher; the Foundry agent none of these; Network Contributor stays one assignment on the shared VNet."
  }
  assert {
    condition = (
      toset(keys(azapi_resource.foundry_project)) == toset(["policy-helper"]) &&
      azapi_resource.foundry_project["policy-helper"].name == "proj-agent-sta-help-dev" &&
      output.agents["policy-helper"].foundry.connection_name == "aiplz-gateway"
    )
    error_message = "The Foundry agent gets its own project in the landing zone's one Foundry resource (its onboarding state adds the gateway connection, ADR-053)."
  }
  assert {
    condition = (
      output.agents["staff-assistant"].container.container_app_name == "ca-agent-sta-asst-dev" &&
      output.agents["leave-planner"].container.container_app_name == "ca-agent-sta-leave-dev" &&
      output.agents["leave-planner"].container.test_job_name == "caj-agent-sta-leave-test-dev" &&
      output.agents["leave-planner"].identity_name == "id-agent-sta-leave-dev-eus2" &&
      output.agents["policy-helper"].container == null && output.agents["staff-assistant"].foundry == null &&
      output.agents["policy-helper"].identity_name == "proj-agent-sta-help-dev" &&
      output.agents["policy-helper"].foundry.model_references == ["aiplz-gateway/gpt-5-mini"] &&
      output.foundry.setup == "basic" && output.foundry.stores == null
    )
    error_message = "Outputs per agent: names and identities of container agents, the project of the Foundry agent (each a separate gateway caller)."
  }
}

run "two_foundry_agents_share_the_standard_stores" {
  command = plan

  variables {
    foundry_setup = "standard"
    agents = {
      staff-assistant = { kind = "container", code = "asst" }
      policy-helper   = { kind = "foundry", code = "help", models = ["gpt-5-mini"] }
      rota-helper     = { kind = "foundry", code = "rota", models = ["gpt-5-mini"] }
    }
    foundry = {
      allowed_ip_ranges = ["203.0.113.7/32"]
    }
  }

  assert {
    condition = (
      length(azurerm_cosmosdb_account.foundry) == 1 && length(azurerm_storage_account.foundry) == 1 && length(azurerm_search_service.foundry) == 1 &&
      length(azurerm_role_assignment.foundry_store) == 8 && length(azurerm_cosmosdb_sql_role_assignment.foundry) == 2 &&
      toset(keys(azapi_update_resource.foundry_capability_settings)) == toset(["policy-helper", "rota-helper"]) &&
      toset([for k in keys(azurerm_role_assignment.foundry_store) : split("/", k)[0]]) == toset(["policy-helper", "rota-helper"])
    )
    error_message = "One set of stores per landing zone; each project gets its four roles, its Cosmos DB role and its capability settings."
  }
}

run "agent_codes_are_unique_in_the_landing_zone" {
  command = plan

  variables {
    agents = {
      staff-assistant = { kind = "container", code = "asst" }
      other-assistant = { kind = "container", code = "asst" }
    }
  }

  expect_failures = [var.agents]
}

run "the_probe_code_is_reserved" {
  command = plan

  variables {
    agents = { prober = { kind = "container", code = "probe" } }
  }

  expect_failures = [var.agents]
}

run "agent_names_must_fit_container_apps" {
  command = plan

  variables {
    workload_code = "abcdef"
    agents        = { staff-assistant = { kind = "container", code = "abcdef" } }
  }

  expect_failures = [var.agents]
}

run "a_landing_zone_hosts_at_least_one_agent" {
  command = plan

  variables {
    agents = {}
  }

  expect_failures = [var.agents]
}

run "agent_kind_is_container_or_foundry" {
  command = plan

  variables {
    agents = { staff-assistant = { kind = "hosted", code = "asst" } }
  }

  expect_failures = [var.agents]
}

run "a_foundry_agent_lists_its_models" {
  command = plan

  variables {
    agents  = { policy-helper = { kind = "foundry", code = "help" } }
    foundry = {}
  }

  expect_failures = [var.agents]
}

run "a_foundry_agent_needs_the_foundry_settings" {
  command = plan

  variables {
    agents = { policy-helper = { kind = "foundry", code = "help", models = ["gpt-5-mini"] } }
  }

  expect_failures = [var.foundry]
}

run "prod_values" {
  command = plan

  variables {
    environment                   = "prod"
    resource_group_name           = "rg-agent-sta-prod-eus2"
    address_space                 = "10.60.20.0/22"
    subnet_container_apps_cidr    = "10.60.20.0/26"
    subnet_private_endpoints_cidr = "10.60.20.64/27"
    gateway_subnet_cidr           = "10.60.16.64/26"
  }

  assert {
    condition     = azurerm_virtual_network.this.name == "vnet-agent-sta-prod-eus2" && azurerm_container_app_environment.this[0].name == "cae-agent-sta-prod-eus2"
    error_message = "prod names"
  }
}

run "wrong_subscription_is_refused" {
  command = plan

  variables {
    subscription_id = "00000000-0000-0000-0000-0000000000ff"
  }

  expect_failures = [azurerm_virtual_network.this]
}

run "address_space_must_be_a_22" {
  command = plan

  variables {
    address_space = "10.60.4.0/24"
  }

  expect_failures = [var.address_space]
}

run "subnet_outside_the_vnet_is_rejected" {
  command = plan

  variables {
    subnet_container_apps_cidr = "10.60.8.0/26"
  }

  expect_failures = [var.subnet_container_apps_cidr]
}

run "container_apps_subnet_too_small" {
  command = plan

  variables {
    subnet_container_apps_cidr = "10.60.4.0/28"
  }

  expect_failures = [var.subnet_container_apps_cidr]
}

run "overlapping_subnets_are_rejected" {
  command = plan

  variables {
    subnet_private_endpoints_cidr = "10.60.4.32/27"
  }

  expect_failures = [var.subnet_private_endpoints_cidr]
}

run "registry_id_must_be_a_registry" {
  command = plan

  variables {
    registry_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg/providers/Microsoft.Storage/storageAccounts/st"
  }

  expect_failures = [var.registry_id]
}

# ---------------------------------------------------------------------------------------------- Foundry (ADR-050)
# New Microsoft Foundry only: one Foundry resource (AIServices, project management on) per landing zone with a project
# per Foundry agent, Agent Service v2 prompt agents whose models are the gateway's (no deployments here).

run "foundry_is_off_without_a_foundry_agent" {
  command = plan

  assert {
    condition = (
      length(azurerm_cognitive_account.foundry) == 0 && length(azapi_resource.foundry_project) == 0 &&
      length(azurerm_cosmosdb_account.foundry) == 0 &&
      output.foundry == null && output.agents["staff-assistant"].foundry == null
    )
    error_message = "Without an agent of kind foundry the landing zone has no Foundry resource at all."
  }
}

run "foundry_basic_setup" {
  command = plan

  variables {
    agents = {
      staff-assistant         = { kind = "container", code = "asst" }
      staff-assistant-foundry = { kind = "foundry", code = "fdry", models = ["gpt-5-mini"] }
    }
    foundry = {
      allowed_ip_ranges = ["203.0.113.7/32"]
    }
  }

  assert {
    condition = (
      azurerm_cognitive_account.foundry[0].kind == "AIServices" && azurerm_cognitive_account.foundry[0].project_management_enabled &&
      azurerm_cognitive_account.foundry[0].local_auth_enabled == false &&
      azurerm_cognitive_account.foundry[0].custom_subdomain_name == azurerm_cognitive_account.foundry[0].name &&
      one(azurerm_cognitive_account.foundry[0].network_acls).default_action == "Deny" &&
      toset(one(azurerm_cognitive_account.foundry[0].network_acls).ip_rules) == toset(["203.0.113.7/32"])
    )
    error_message = "A new Foundry resource: kind AIServices with project management, Entra only, its endpoint closed but for allowed_ip_ranges (Azure Policy 037eea7a)."
  }
  assert {
    condition = (
      azapi_resource.foundry_project["staff-assistant-foundry"].type == "Microsoft.CognitiveServices/accounts/projects@2026-07-15-preview" &&
      azapi_resource.foundry_project["staff-assistant-foundry"].name == "proj-agent-sta-fdry-dev" &&
      azapi_resource.foundry_project["staff-assistant-foundry"].identity[0].type == "SystemAssigned" &&
      azapi_resource.foundry_project["staff-assistant-foundry"].tags["agent"] == "staff-assistant-foundry" &&
      !can(azapi_resource.foundry_project["staff-assistant-foundry"].body.properties.capabilitySettings)
    )
    error_message = "A Foundry project (accounts/projects) per Foundry agent, with a system-assigned identity; basic setup declares no stores."
  }
  assert {
    condition = (
      output.agents["staff-assistant-foundry"].foundry.model_references == ["aiplz-gateway/gpt-5-mini"] && output.foundry.setup == "basic" &&
      output.agents["staff-assistant-foundry"].foundry.connection_name == "aiplz-gateway" &&
      output.agents["staff-assistant-foundry"].foundry.project_endpoint == "https://${local.names.foundry_account}.services.ai.azure.com/api/projects/proj-agent-sta-fdry-dev" &&
      output.foundry.stores == null && output.foundry.account_name == local.names.foundry_account
    )
    error_message = "Agents name the model <connection>/<deployment>; the project endpoint is the Foundry resource's services.ai.azure.com host."
  }
  assert {
    condition = (
      length(azurerm_cosmosdb_account.foundry) == 0 && length(azurerm_storage_account.foundry) == 0 &&
      length(azurerm_search_service.foundry) == 0 && length(azapi_update_resource.foundry_capability_settings) == 0 &&
      length(azurerm_role_assignment.foundry_store) == 0
    )
    error_message = "Basic setup: agent state in Microsoft-managed storage, nothing else in the landing zone."
  }
}

run "foundry_standard_setup_keeps_agent_state_here" {
  command = plan

  variables {
    foundry_setup = "standard"
    agents = {
      staff-assistant         = { kind = "container", code = "asst" }
      staff-assistant-foundry = { kind = "foundry", code = "fdry", models = ["gpt-5-mini"] }
    }
    foundry = {
      allowed_ip_ranges = ["203.0.113.7/32"]
    }
  }

  assert {
    condition = (
      azurerm_cosmosdb_account.foundry[0].local_authentication_enabled == false &&
      contains([for c in azurerm_cosmosdb_account.foundry[0].capabilities : c.name], "EnableServerless") &&
      azurerm_storage_account.foundry[0].shared_access_key_enabled == false &&
      one(azurerm_storage_account.foundry[0].network_rules).default_action == "Deny" &&
      toset(one(azurerm_storage_account.foundry[0].network_rules).ip_rules) == toset(["203.0.113.7"]) &&
      azurerm_search_service.foundry[0].local_authentication_enabled == false &&
      toset(azurerm_search_service.foundry[0].allowed_ips) == toset(["203.0.113.7/32"])
    )
    error_message = "Cosmos DB (serverless), Storage and AI Search, Entra only; Storage and Search closed but for allowed_ip_ranges and trusted services."
  }
  assert {
    condition = (
      toset([for r in azurerm_role_assignment.foundry_store : r.role_definition_name]) == toset(["Cosmos DB Operator", "Storage Blob Data Contributor", "Search Index Data Contributor", "Search Service Contributor"]) &&
      length(azurerm_cosmosdb_sql_role_assignment.foundry) == 1
    )
    error_message = "The project identity's roles on its stores (Cosmos DB Built-in Data Contributor as a Cosmos DB role)."
  }
  assert {
    condition = (
      azapi_update_resource.foundry_capability_settings["staff-assistant-foundry"].type == "Microsoft.CognitiveServices/accounts/projects@2026-07-15-preview" &&
      toset(keys(azapi_update_resource.foundry_capability_settings["staff-assistant-foundry"].body.properties.capabilitySettings)) == toset(["documentStore", "blobStore", "vectorStore"]) &&
      output.foundry.setup == "standard"
    )
    error_message = "Standard setup: the project's capability settings name its document, blob and vector stores (not capability hosts)."
  }
  assert {
    condition     = azurerm_storage_account.foundry[0].name == local.names.foundry_storage && can(regex("^[a-z0-9]{3,24}$", azurerm_storage_account.foundry[0].name))
    error_message = "The storage account name is valid."
  }
}

run "foundry_standard_needs_an_ip_rule" {
  command = plan

  variables {
    foundry_setup = "standard"
    agents        = { staff-assistant-foundry = { kind = "foundry", code = "fdry", models = ["gpt-5-mini"] } }
    foundry       = {}
  }

  expect_failures = [var.foundry_setup]
}

run "foundry_setup_is_basic_or_standard" {
  command = plan

  variables {
    foundry_setup = "hub"
  }

  expect_failures = [var.foundry_setup]
}
