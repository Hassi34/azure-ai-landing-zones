# How zava-staff-knowledge-assistant instantiates the agent landing zone template (ska ADR-0001,
# ADR-0004). In that repository this folder is `infra/` and the module source becomes the prefixed tag:
#
#   source = "git::https://dev.azure.com/<org>/zava/_git/zava-ai-platform//agent-landing-zone?ref=agent-landing-zone/v1.0.0"
#
# (platform ADR-0089, ADR-0090). The vended spoke and route table are looked up by their deterministic
# names (platform ADR-0080); only the gateway values come from tfvars and the key from a secret variable.

locals {
  workload = "ska"

  # Criticality follows the RPO/RTO tiers (platform ADR-0063): prod Tier1, dev Tier2.
  criticality = { dev = "Tier2", prod = "Tier1" }
}

module "naming" {
  source = "../../../../zava-platform/modules/naming"

  workload    = local.workload
  environment = var.environment
  location    = var.location
}

module "naming_network" {
  source = "../../../../zava-platform/modules/naming"

  workload    = "${local.workload}-network"
  environment = var.environment
  location    = var.location
}

# Created by subscription vending (platform ADR-0055): vnet-ska-<env>-eus2-001 and rt-ska-<env>-eus2-001 in
# rg-ska-network-<env>-eus2-001.
data "azurerm_virtual_network" "spoke" {
  name                = module.naming.names.virtual_network
  resource_group_name = module.naming_network.names.resource_group
}

data "azurerm_route_table" "spoke" {
  name                = module.naming.names.route_table
  resource_group_name = module.naming_network.names.resource_group
}

module "agent_landing_zone" {
  source = "../.."

  workload    = local.workload
  environment = var.environment
  location    = var.location

  tags = {
    owner               = "App-ska-Owners"
    cost_center         = "clinical-apps"
    data_classification = "PHI"
    criticality         = local.criticality[var.environment]
    compliance_scope    = "HIPAA"
    managed_by          = "zava-staff-knowledge-assistant/infra"
  }

  # rg-ska-<env>-eus2-001 is created by subscription vending (template default).

  virtual_network_id = data.azurerm_virtual_network.spoke.id
  route_table_id     = data.azurerm_route_table.spoke.id

  # AI trace workspace and AMPLS: template defaults (sub-aigw-<env> / sub-platform, deterministic names).

  ai_gateway = {
    endpoint = var.ai_gateway_endpoint
    audience = var.ai_gateway_audience
    models   = var.ai_gateway_models
  }
  ai_gateway_subscription_key         = var.ai_gateway_subscription_key
  ai_gateway_subscription_key_version = var.ai_gateway_subscription_key_version

  foundry_projects = {
    assistant = {
      display_name = "Staff knowledge assistant"
      description  = "Answers staff questions from synthetic policies, SOPs and formulary documents (ska ADR-0001)."
    }
  }

  # Blob corpus; SharePoint content is indexed into the same AI Search service (ska ADR-0002, ADR-0003).
  documents_containers = ["policies", "sops", "formulary"]

  # Corp-PHI: no web grounding (ai-platform ADR-0024). Human-approval workflows would enable the
  # Durable Task Scheduler + Container Apps pair (ai-platform ADR-0026, ADR-0034).
  enable_grounding_with_bing    = false
  enable_container_apps         = var.enable_container_apps
  enable_durable_task_scheduler = var.enable_durable_task_scheduler

  app_configuration_sku = var.environment == "prod" ? "standard" : "developer"
  key_vault = {
    soft_delete_retention_days = var.environment == "prod" ? 90 : 7
  }
}
