# Names (platform ADR-0020, ADR-0058, ADR-0081) and tags (platform ADR-0021) from zava-platform's shared
# modules, by relative path: the pipelines check zava-platform out next to this repository
# (portal ADR-0100). Abbreviations the shared module doesn't define are CAF's: stapp, cae, ca, cosmos, cr,
# appi.

module "naming" {
  source = "../../zava-platform/modules/naming"

  workload    = "portal"
  environment = var.environment
  location    = var.location
  unique_seed = data.azurerm_client_config.current.subscription_id
}

module "naming_network" {
  source = "../../zava-platform/modules/naming"

  workload    = "portal-network"
  environment = var.environment
  location    = var.location
}

module "naming_backend" {
  source = "../../zava-platform/modules/naming"

  workload    = "portal-backend"
  environment = var.environment
  location    = var.location
}

# The gateway's names carry a suffix seeded with sub-aigw-<env>'s ID (gateway/modules/naming).
module "naming_gateway" {
  source = "../../zava-platform/modules/naming"

  workload    = "aigw"
  environment = var.environment
  location    = var.location
  unique_seed = local.gateway_subscription_id
}

module "tags" {
  source = "../../zava-platform/modules/tags"

  owner               = var.tags.owner
  cost_center         = var.tags.cost_center
  environment         = var.environment
  application         = var.tags.application
  data_classification = var.tags.data_classification
  criticality         = var.tags.criticality
  compliance_scope    = var.tags.compliance_scope
  managed_by          = "zava-agent-portal/infra"
}

locals {
  region = module.naming.region_code
  stem   = "portal-${var.environment}-${local.region}"
  suffix = module.naming.suffix
  tags   = module.tags.tags

  names = {
    # Created by subscription vending (platform ADR-0085, ADR-0258): read only here.
    resource_group         = module.naming.names.resource_group         # rg-portal-<env>-eus2-001
    network_resource_group = module.naming_network.names.resource_group # rg-portal-network-<env>-eus2-001
    virtual_network        = module.naming.names.virtual_network        # vnet-portal-<env>-eus2-001
    route_table            = module.naming.names.route_table            # rt-portal-<env>-eus2-001

    # Created here.
    subnet_container_apps     = "${module.naming.names.subnet}-aca"
    subnet_private_endpoints  = "${module.naming.names.subnet}-pe"
    backend_identity          = module.naming_backend.names.user_assigned_identity # id-portal-backend-<env>-eus2-001
    static_web_app            = "stapp-${local.stem}-001"
    container_app_environment = "cae-${local.stem}-001"
    container_app             = "ca-portal-api-${var.environment}-${local.region}-001" # 32 characters at most
    cosmos                    = "cosmos-${local.stem}-${local.suffix}"                 # globally unique
    cosmos_private_endpoint   = "${module.naming.names.private_endpoint}-cosmos"
    container_registry        = "crportal${var.environment}${local.region}${local.suffix}" # globally unique
    application_insights      = "appi-${local.stem}-001"
  }

  cosmos = {
    database  = "portal"
    container = "conversations"
  }

  # The AI gateway of the same environment (gateway-names: zava-ai-platform/gateway/modules/naming).
  # Its subscription name is a separate local: the names below depend on the subscription found by it.
  gateway_subscription_name = coalesce(var.gateway.subscription_name, "sub-aigw-${var.environment}")
  gateway = {
    resource_group  = "rg-aigw-${var.environment}-${local.region}-001"
    apim            = "apim-aigw-${var.environment}-${local.region}-${module.naming_gateway.suffix}"
    api_center      = "apic-aigw-${var.environment}-${local.region}-${module.naming_gateway.suffix}"
    key_vault       = module.naming_gateway.key_vault
    trace_workspace = "log-aigw-trace-${var.environment}-${local.region}-001"
  }

  # Hub AMPLS in the platform subscription (platform ADR-0120, ADR-0046).
  ampls = {
    subscription_name = var.monitoring.platform_subscription_name
    resource_group    = "rg-hub-${local.region}-001"
    name              = "ampls-hub-${local.region}-001"
  }

  # Entra app registrations of zava-platform/identity (platform ADR-0108, ADR-0109).
  apps = {
    portal  = "app-portal-${var.environment}"
    gateway = "app-aigw-${var.environment}"
  }
}
