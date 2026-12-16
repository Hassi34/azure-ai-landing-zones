# =============================================================================
# naming: the one naming contract of the lab (ADR-020), shared by all three repositories.
#
# Pattern: <type>-<workload>-<env>-<region>[-<suffix>] with CAF abbreviations; the suffix is used only where
# a name must be globally unique. The suffix is derived from the subscription ID (as AI Citadel's naming module
# does), so every stack in every repository computes the same names without reading another stack's state.
# Set `suffix` only to move away from a name that is still held by a soft-deleted resource.
# =============================================================================

locals {
  suffix         = coalesce(var.suffix, substr(sha256("${lower(var.subscription_id)}/aiplz"), 0, 5))
  location_short = local.location_abbreviations[var.location]
  env            = var.environment
  region         = local.location_short

  location_abbreviations = {
    eastus2       = "eus2"
    eastus        = "eus"
    centralus     = "cus"
    westus3       = "wus3"
    swedencentral = "swc"
  }

  # ---------------------------------------------------------------------------------------- shared (no environment)
  shared = {
    state_resource_group  = "rg-aiplz-tfstate-${local.region}"
    state_storage_account = "staiplztf${local.suffix}"
    cicd_resource_group   = "rg-aiplz-cicd-${local.region}"
    governance_budget     = "budget-aiplz-subscription"
    state_containers = {
      bootstrap      = "tfstate-bootstrap"
      platform       = "tfstate-platform"
      gateway_config = "tfstate-gateway-config"
    }
  }

  # ---------------------------------------------------------------------------------------- private DNS zones
  # key_vault: the workload landing zones' Key Vaults (ADR-053). The zone lives in the hub like the others; each landing
  # zone's attachment (aiplz-gateway-config stacks/landing-zone) links it to the landing zone VNet and writes its vault's
  # record, so a workload's agents resolve their own vault privately.
  private_dns_zones = {
    apim_gateway       = "privatelink.azure-api.net"
    cognitive_services = "privatelink.cognitiveservices.azure.com"
    openai             = "privatelink.openai.azure.com"
    ai_services        = "privatelink.services.ai.azure.com"
    key_vault          = "privatelink.vaultcore.azure.net"
  }

  # Zones of optional components: created by the network stack only when their switch is on.
  #   event_hubs  the usage pipeline's Event Hubs namespace (usage_pipeline_enabled, ADR-051); private endpoint group
  #               namespace (learn.microsoft.com/azure/private-link/private-endpoint-dns)
  optional_private_dns_zones = {
    event_hubs = "privatelink.servicebus.windows.net"
  }

  # ---------------------------------------------------------------------------------------- AI platform (per environment)
  platform = local.env == null ? null : {
    resource_groups = {
      network     = "rg-aiplz-net-${local.env}-${local.region}"
      monitoring  = "rg-aiplz-mon-${local.env}-${local.region}"
      ai_services = "rg-aiplz-ai-${local.env}-${local.region}"
      gateway     = "rg-aiplz-gw-${local.env}-${local.region}"
    }
    hub_virtual_network = "vnet-aiplz-hub-${local.env}-${local.region}"
    subnets = {
      apim_outbound     = "snet-apim-out"
      private_endpoints = "snet-pe"
      functions         = "snet-func" # only with usage_pipeline_enabled (ADR-051): the usage ledger function's VNet integration
    }
    network_security_groups = {
      apim_outbound     = "nsg-aiplz-apim-out-${local.env}-${local.region}"
      private_endpoints = "nsg-aiplz-pe-${local.env}-${local.region}"
      functions         = "nsg-aiplz-func-${local.env}-${local.region}" # only with usage_pipeline_enabled (ADR-051)
    }
    application_security_groups = {
      apim_private_endpoint     = "asg-aiplz-apim-pe-${local.env}-${local.region}"
      foundry_private_endpoint  = "asg-aiplz-aif-pe-${local.env}-${local.region}"
      deid_private_endpoint     = "asg-aiplz-deid-pe-${local.env}-${local.region}" # only with deid_enabled (ADR-048)
      eventhub_private_endpoint = "asg-aiplz-evh-pe-${local.env}-${local.region}"  # only with usage_pipeline_enabled (ADR-051)
    }
    log_analytics_workspace  = "log-aiplz-${local.env}-${local.region}"
    application_insights     = "appi-aiplz-${local.env}-${local.region}"
    action_group             = "ag-aiplz-${local.env}-${local.region}"
    foundry_account          = "aif-aiplz-${local.env}-${local.region}-${local.suffix}"
    foundry_private_endpoint = "pe-aif-aiplz-${local.env}"
    # Optional Health Data Services de-identification service (ADR-048). No CAF abbreviation exists; the name allows
    # 3-24 letters, digits and hyphens (^[a-zA-Z0-9-]{3,24}$, ARM reference of Microsoft.HealthDataAIServices/
    # deidServices), so no suffix: the service URL is generated (<id>.api.<region>.deid.azure.com), not this name.
    deid_service          = "deid-aiplz-${local.env}-${local.region}"
    deid_private_endpoint = "pe-deid-aiplz-${local.env}"
    apim                  = "apim-aiplz-${local.env}-${local.region}-${local.suffix}"
    apim_private_endpoint = "pe-apim-aiplz-${local.env}"
    apim_logger           = "appi-logger"
    gateway_entra_app     = "app-aigw-${local.env}"
    gateway_audience      = "api://app-aigw-${local.env}"
    apim_host             = "apim-aiplz-${local.env}-${local.region}-${local.suffix}.azure-api.net"
    lab_state_tag         = "lab-state"
    hub_dns_link          = "link-vnet-aiplz-hub-${local.env}"

    # Optional per-request usage pipeline (ADR-051): APIM -> Event Hub -> usage ledger function -> AiplzUsage_CL in
    # the central workspace. Globally unique names carry the suffix: the Event Hubs namespace (6-50 characters,
    # <name>.servicebus.windows.net), the function app (<name>.azurewebsites.net; at most 32 characters so its host ID
    # is the whole name) and the storage account (3-24 lowercase letters and digits).
    usage_pipeline = {
      event_hubs_namespace     = "evhns-aiplz-${local.env}-${local.region}-${local.suffix}"
      event_hub                = "aiplz-usage"
      consumer_group           = "usage-ledger"
      private_endpoint         = "pe-evhns-aiplz-${local.env}"
      apim_logger              = "usage-eventhub-logger"
      identity                 = "id-aiplz-usage-${local.env}-${local.region}"
      storage_account          = "staiplzfn${local.env}${local.suffix}"
      deployment_container     = "usage-ledger-package"
      service_plan             = "asp-aiplz-usage-${local.env}-${local.region}"
      function_app             = "func-aiplz-usage-${local.env}-${local.region}-${local.suffix}"
      data_collection_endpoint = "dce-aiplz-usage-${local.env}-${local.region}"
      data_collection_rule     = "dcr-aiplz-usage-${local.env}-${local.region}"
      table                    = "AiplzUsage_CL"
      stream                   = "Custom-AiplzUsage"
    }
  }

  # ---------------------------------------------------------------------------------------- agent landing zone (per workload, per environment)
  # One landing zone per agent workload (ADR-052): these names carry the workload code only. The agents of the
  # workload get their own names below (`agents`).
  landing_zone = (local.env == null || var.workload_code == null) ? null : {
    workload                                        = "agent-${var.workload_code}"
    resource_group                                  = "rg-agent-${var.workload_code}-${local.env}-${local.region}"
    shared_resource_group                           = "rg-agent-${var.workload_code}-shared-${local.region}"
    container_registry                              = "cragent${var.workload_code}${local.suffix}"
    virtual_network                                 = "vnet-agent-${var.workload_code}-${local.env}-${local.region}"
    subnets                                         = { container_apps = "snet-aca", private_endpoints = "snet-pe" }
    network_security_group                          = "nsg-agent-${var.workload_code}-aca-${local.env}-${local.region}"
    network_security_group_private_endpoints        = "nsg-agent-${var.workload_code}-pe-${local.env}-${local.region}"
    log_analytics_workspace                         = "log-agent-${var.workload_code}-${local.env}-${local.region}"
    container_app_env                               = "cae-agent-${var.workload_code}-${local.env}-${local.region}"
    container_app_env_infrastructure_resource_group = "rg-agent-${var.workload_code}-cae-${local.env}-${local.region}"
    probe_identity                                  = "id-agent-${var.workload_code}-probe-${local.env}-${local.region}"
    state_container                                 = "tfstate-agent-${var.workload_code}"
    # The landing zone's optional Foundry resource (modules/agent-landing-zone, ADR-050), created once when the workload
    # has a Foundry agent: kind AIServices, its name is its custom subdomain, so globally unique. Each Foundry agent gets
    # its own project (agents below) with a connection to the gateway named foundry_gateway_connection (3-33 characters;
    # agents name models <connection>/<deployment>). The standard setup's agent-state stores are shared by the
    # landing zone's projects: Cosmos DB (3-44 lowercase), Storage (3-24 lowercase letters and digits), AI Search.
    foundry_account            = "aif-agent-${var.workload_code}-${local.env}-${local.region}-${local.suffix}"
    foundry_gateway_connection = "aiplz-gateway"
    foundry_cosmos             = "cosmos-agent-${var.workload_code}-${local.env}-${local.suffix}"
    foundry_storage            = "stagent${var.workload_code}${local.env}${local.suffix}"
    foundry_search             = "srch-agent-${var.workload_code}-${local.env}-${local.suffix}"
    # The landing zone's Key Vault (ADR-053): each onboarded agent's gateway key, written by aiplz-gateway-config.
    # Globally unique (<name>.vault.azure.net) and 3-24 characters, so compact like the storage account: a 6-character
    # workload code in prod still fits. Its private endpoint sits in the landing zone's snet-pe.
    key_vault                  = "kvagent${var.workload_code}${local.env}${local.suffix}"
    key_vault_private_endpoint = "pe-kv-agent-${var.workload_code}-${local.env}"
  }

  # ---------------------------------------------------------------------------------------- gateway access per agent
  # Products and subscription keys on top of Entra identity (ADR-053), keyed by the agent's name (its onboarding file,
  # onboarding/<env>/<agent>.yaml): aiplz-gateway-config's onboarding state creates the APIM product and subscription
  # (both <product_prefix><agent>) and writes the key to the secret <gateway_key_name_prefix><agent> in the landing
  # zone's Key Vault, where the agent reads it at run time. Prefixes only: the agent name comes from the caller.
  gateway_access = {
    product_prefix          = "aiplz-"
    subscription_prefix     = "aiplz-"
    gateway_key_name_prefix = "aiplz-gateway-key-"
    key_header              = "api-key"
  }

  # ---------------------------------------------------------------------------------------- agents (per agent of the workload)
  # Every name an agent owns carries the workload code and the agent code (ADR-052): a container agent's Container App,
  # its smoke-test job and its user-assigned identity (the gateway caller), a Foundry agent's project. Each code gets
  # every name; the landing zone module uses the ones of the agent's kind.
  agents = local.landing_zone == null ? {} : {
    for code in var.agent_codes : code => {
      container_app   = "ca-agent-${var.workload_code}-${code}-${local.env}"
      test_job        = "caj-agent-${var.workload_code}-${code}-test-${local.env}"
      identity        = "id-agent-${var.workload_code}-${code}-${local.env}-${local.region}"
      foundry_project = "proj-agent-${var.workload_code}-${code}-${local.env}"
    }
  }

  # ---------------------------------------------------------------------------------------- pipeline identities (per environment)
  # Repository keys: platform, gwcfg (aiplz-gateway-config) and agent-<workload code>. Service connection names follow the repository name.
  pipeline_repositories = {
    platform = { repo = "aiplz-platform", identity = "aiplz-platform" }
    gwcfg    = { repo = "aiplz-gateway-config", identity = "aiplz-gwcfg" }
  }
  pipelines = local.env == null ? null : {
    for key, r in merge(local.pipeline_repositories, var.workload_code == null ? {} : {
      "agent-${var.workload_code}" = { repo = var.workload_repository_name, identity = "agent-${var.workload_code}" }
      }) : key => {
      plan_identity            = "id-${r.identity}-plan-${local.env}"
      apply_identity           = "id-${r.identity}-apply-${local.env}"
      plan_service_connection  = "sc-${r.repo}-${local.env}-plan"
      apply_service_connection = "sc-${r.repo}-${local.env}-apply"
      environment              = "${r.repo}-${local.env}"
    }
  }
}
