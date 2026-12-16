# A template module may not call modules/naming (one level of module nesting, as AI Citadel's check-module-depth),
# so the names are computed here. tests/agent-landing-zone.tftest.hcl runs modules/naming and asserts that every name
# below equals its `landing_zone` and `agents` outputs: a drift fails the tests.
locals {
  location_abbreviations = {
    eastus2       = "eus2"
    eastus        = "eus"
    centralus     = "cus"
    westus3       = "wus3"
    swedencentral = "swc"
  }
  # Regional Storage service tag (ACR without a private endpoint serves image layers from regional storage).
  storage_service_tags = {
    eastus2       = "Storage.EastUS2"
    eastus        = "Storage.EastUS"
    centralus     = "Storage.CentralUS"
    westus3       = "Storage.WestUS3"
    swedencentral = "Storage.SwedenCentral"
  }

  region = local.location_abbreviations[var.location]
  base   = "agent-${var.workload_code}"
  # The global-name suffix, derived exactly as modules/naming derives it.
  suffix = coalesce(var.name_suffix, substr(sha256("${lower(var.subscription_id)}/aiplz"), 0, 5))

  names = {
    virtual_network                                 = "vnet-${local.base}-${var.environment}-${local.region}"
    subnet_container_apps                           = "snet-aca"
    subnet_private_endpoints                        = "snet-pe"
    network_security_group                          = "nsg-${local.base}-aca-${var.environment}-${local.region}"
    network_security_group_private_endpoints        = "nsg-${local.base}-pe-${var.environment}-${local.region}"
    log_analytics_workspace                         = "log-${local.base}-${var.environment}-${local.region}"
    container_app_env                               = "cae-${local.base}-${var.environment}-${local.region}"
    container_app_env_infrastructure_resource_group = "rg-${local.base}-cae-${var.environment}-${local.region}"
    probe_identity                                  = "id-${local.base}-probe-${var.environment}-${local.region}"
    foundry_account                                 = "aif-${local.base}-${var.environment}-${local.region}-${local.suffix}"
    foundry_gateway_connection                      = "aiplz-gateway"
    foundry_cosmos                                  = "cosmos-${local.base}-${var.environment}-${local.suffix}"
    foundry_storage                                 = "stagent${var.workload_code}${var.environment}${local.suffix}"
    foundry_search                                  = "srch-${local.base}-${var.environment}-${local.suffix}"
    key_vault                                       = "kvagent${var.workload_code}${var.environment}${local.suffix}"
    key_vault_private_endpoint                      = "pe-kv-${local.base}-${var.environment}"
  }

  # Each container agent's gateway key in the landing zone's Key Vault (ADR-053), as modules/naming gateway_access
  # names it: written by aiplz-gateway-config's onboarding state, read by the agent at run time.
  gateway_key_name_prefix = "aiplz-gateway-key-"

  # Per agent (ADR-052), keyed by agent name: the names modules/naming gives the agent's code.
  agent_names = {
    for name, a in var.agents : name => {
      container_app   = "ca-${local.base}-${a.code}-${var.environment}"
      test_job        = "caj-${local.base}-${a.code}-test-${var.environment}"
      identity        = "id-${local.base}-${a.code}-${var.environment}-${local.region}"
      foundry_project = "proj-${local.base}-${a.code}-${var.environment}"
    }
  }
  container_agents = { for name, a in var.agents : name => a if a.kind == "container" }
  foundry_agents   = { for name, a in var.agents : name => a if a.kind == "foundry" }

  tags = merge({
    workload   = local.base
    env        = var.environment
    managed_by = "terraform"
  }, var.tags)
  # Per-agent resources also name their agent (cost and ownership per agent inside the workload).
  agent_tags = { for name in keys(var.agents) : name => merge(local.tags, { agent = name }) }
}
