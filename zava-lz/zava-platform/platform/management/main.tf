module "names" {
  source = "../names"

  location = var.location
  subscription_ids = {
    management   = var.subscription_ids.platform
    connectivity = var.subscription_ids.platform
  }
}

module "tags" {
  source = "../../modules/tags"

  owner               = "Platform-Owners"
  cost_center         = "platform"
  environment         = "shared"
  application         = "management"
  data_classification = "Confidential" # logs can hold sensitive values
  criticality         = "Tier0"
  managed_by          = "zava-platform/platform/management"
}

locals {
  names = module.names.management
}

# Central workspace, AMA identity and data collection rules referenced by the ALZ policies
# (platform ADR-0044, ADR-0045, ADR-0047, ADR-0201). No Automation account, no Sentinel (ADR-0049).
module "management" {
  source  = "Azure/avm-ptn-alz-management/azurerm"
  version = "0.10.0"

  location                        = var.location
  resource_group_name             = local.names.resource_group_name
  resource_group_creation_enabled = true
  log_analytics_workspace_name    = local.names.log_analytics_workspace_name

  automation_account_name                    = null
  linked_automation_account_creation_enabled = false

  log_analytics_workspace_sku                             = "PerGB2018"
  log_analytics_workspace_retention_in_days               = var.log_analytics.retention_in_days
  log_analytics_workspace_daily_quota_gb                  = var.log_analytics.daily_quota_gb
  log_analytics_workspace_internet_ingestion_enabled      = var.log_analytics.internet_ingestion_enabled
  log_analytics_workspace_internet_query_enabled          = var.log_analytics.internet_query_enabled
  log_analytics_workspace_local_authentication_enabled    = false
  log_analytics_workspace_allow_resource_only_permissions = true

  # VM insights only (jumpbox); no AKS in Zava.
  log_analytics_solution_plans = [{ product = "OMSGallery/VMInsights" }]

  user_assigned_managed_identities = {
    ama = { name = local.names.ama_identity_name }
  }

  data_collection_rules = {
    change_tracking = { name = local.names.dcr_names.change_tracking }
    vm_insights     = { name = local.names.dcr_names.vm_insights }
    defender_sql    = { name = local.names.dcr_names.defender_sql }
  }

  tags             = module.tags.tags
  enable_telemetry = var.enable_telemetry
}

# Six-year total retention for the audit table set (platform ADR-0072). Interactive retention stays at
# the workspace's 90 days; the rest is long-term (archive) retention.
resource "azapi_update_resource" "audit_table_retention" {
  for_each = var.audit_tables

  type      = "Microsoft.OperationalInsights/workspaces/tables@2023-09-01"
  name      = each.key
  parent_id = module.management.resource_id

  body = {
    properties = {
      retentionInDays      = var.log_analytics.retention_in_days
      totalRetentionInDays = var.log_analytics.audit_total_retention_days
    }
  }
}

# Entra ID audit log into the central workspace (platform ADR-0064, ADR-0072, ADR-0211). Sign-in logs
# need Entra ID P1 and are not exported.
resource "azurerm_monitor_aad_diagnostic_setting" "entra_audit" {
  count = var.enable_entra_audit_export ? 1 : 0

  name                       = "diag-entra-${local.names.log_analytics_workspace_name}"
  log_analytics_workspace_id = module.management.resource_id

  enabled_log {
    category = "AuditLogs"
  }
}
