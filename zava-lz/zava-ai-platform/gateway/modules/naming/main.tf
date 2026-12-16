# =============================================================================
# NAMING — the naming contract shared by every stack.
#
# Zava fork: a wrapper around the shared naming module of zava-platform
# (platform ADR-0020, ADR-0058; ai-platform ADR-0100). Names follow
#
#   <abbreviation>-<workload>-<environment>-<region>-<nnn>[-<purpose>]
#
# and globally unique names replace the instance number with the shared module's
# deterministic 4-character suffix (sha256 of subscription ID, workload, environment,
# region). Every stack computes the same names without reading another stack's
# state, as upstream; the output keys are upstream's, so the stacks are unchanged.
# name_overrides always win.
# =============================================================================

module "caf" {
  source = "../../../../zava-platform/modules/naming"

  workload    = var.workload
  environment = var.environment
  location    = var.location
  instance    = var.instance
  unique_seed = var.subscription_id
}

locals {
  region   = module.caf.region_code
  instance = format("%03d", var.instance)
  seed     = coalesce(var.unique_seed, module.caf.suffix)

  # aigw-dev-eus2, aigw-dev-eus2-001, aigw-dev-eus2-<seed>, aigwdeveus2
  stem    = "${var.workload}-${var.environment}-${local.region}"
  base    = "${local.stem}-${local.instance}"
  unique  = "${local.stem}-${local.seed}"
  compact = replace("${var.workload}${var.environment}${local.region}", "/[^a-z0-9]/", "")

  generated = {
    # Resource groups. The workload group and the spoke are created by subscription vending
    # (platform ADR-0077, ADR-0085); the gateway stacks only read them.
    resource_group         = module.caf.names.resource_group
    network_resource_group = "rg-${var.workload}-network-${var.environment}-${local.region}-${local.instance}"

    # Terraform state and pipeline identities, created by subscription vending (platform ADR-0085).
    state_resource_group = "rg-tfstate-${var.workload}-${var.environment}-${local.region}-${local.instance}"
    pipeline_plan        = "id-${var.workload}-plan-${var.environment}-${local.region}-${local.instance}"
    pipeline_apply       = "id-${var.workload}-apply-${var.environment}-${local.region}-${local.instance}"

    # Entra app registration of zava-platform/identity (platform ADR-0108): tenant-wide, no suffix.
    gateway_app = "app-${var.workload}-${var.environment}"

    # Network: the vended spoke and route table, and the subnets stacks/network adds to it.
    virtual_network  = module.caf.names.virtual_network
    route_table      = module.caf.names.route_table
    route_table_apim = "${module.caf.names.route_table}-apim"
    subnet_apim      = "${module.caf.names.subnet}-apim"
    subnet_pe        = "${module.caf.names.subnet}-pe"
    subnet_logic_app = "${module.caf.names.subnet}-logic"
    subnet_agent     = "${module.caf.names.subnet}-agent"
    subnet_ase       = "${module.caf.names.subnet}-ase"
    subnet_cicd      = "${module.caf.names.subnet}-cicd"

    # App hosting (globally unique: <name>.appserviceenvironment.net)
    app_service_environment = "ase-${local.unique}"

    # Platform
    apim               = "apim-${local.unique}"
    key_vault          = "${trimsuffix(substr("kv-${local.stem}", 0, 19), "-")}-${local.seed}"
    cosmos             = "cosmos-${local.unique}"
    eventhub_namespace = "evhns-${local.unique}"
    # The AI trace workspace of the environment (ai-platform ADR-0027): agent landing zones bind
    # their Application Insights to it by this name.
    log_analytics = "log-${var.workload}-trace-${var.environment}-${local.region}-${local.instance}"
    uami_apim     = "${module.caf.names.user_assigned_identity}-apim"
    uami_usage    = "${module.caf.names.user_assigned_identity}-usage"
    redis         = "redis-${local.unique}"
    api_center    = "apic-${local.unique}"
    # Standalone Language (TextAnalytics) and Content Safety accounts: custom subdomains, so globally unique.
    language_service        = "lang-${local.unique}"
    content_safety          = "cs-${local.unique}"
    storage_logic           = substr("st${local.compact}logic${local.seed}", 0, 24)
    logic_app               = "logic-${local.unique}"
    logic_content_share     = "logic-content-${local.seed}"
    app_service_plan        = "asp-${local.base}-logic"
    logic_app_code_artifact = "usage-ingestion-logicapp-${local.seed}"
  }

  names = merge(local.generated, { for k, v in var.name_overrides : k => v if v != null && v != "" })

  # Private DNS zones the gateway uses (greenfield: created by stacks/network,
  # looked up by name in platform). Logical key => zone name.
  private_dns_zones = {
    key_vault          = "privatelink.vaultcore.azure.net"
    cosmos_db          = "privatelink.documents.azure.com"
    event_hub          = "privatelink.servicebus.windows.net"
    cognitive_services = "privatelink.cognitiveservices.azure.com"
    openai             = "privatelink.openai.azure.com"
    storage_blob       = "privatelink.blob.core.windows.net"
    storage_file       = "privatelink.file.core.windows.net"
    storage_table      = "privatelink.table.core.windows.net"
    storage_queue      = "privatelink.queue.core.windows.net"
    monitor            = "privatelink.monitor.azure.com"
    apim_gateway       = "privatelink.azure-api.net"
    ai_services        = "privatelink.services.ai.azure.com"
    redis              = "privatelink.redis.azure.net"
  }

  # Zones only some configurations need; stacks/network creates them on request,
  # platform looks them up only when it uses them.
  private_dns_optional_zones = {
    logic_app = "privatelink.azurewebsites.net" # Workflow Standard Logic App private endpoint
  }

  # The other zones of an Azure Monitor Private Link Scope's private endpoint (besides
  # monitor and storage_blob above), created and linked only when the workload deploys one.
  private_dns_monitor_zones = {
    monitor_oms      = "privatelink.oms.opinsights.azure.com"
    monitor_ods      = "privatelink.ods.opinsights.azure.com"
    monitor_agentsvc = "privatelink.agentsvc.azure-automation.net"
  }

  # Foundry (AIServices) accounts: custom subdomains, so globally unique. The first is
  # aif-<workload>-<env>-<region>-<seed>, further ones get -<index>.
  foundry_prefix = "aif-${local.unique}"
  foundry_account_names = [
    for i, n in var.foundry_instance_names : n != "" ? n : (i == 0 ? local.foundry_prefix : "${local.foundry_prefix}-${i}")
  ]
}
