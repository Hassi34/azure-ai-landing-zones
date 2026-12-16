# Policy parameters, enforcement rollout and Zava modifications of library assignments.

# The same architecture without modifications: the authoritative list of assignment names per
# management group, so the rollout switch can address every assignment (platform ADR-0203).
data "alz_architecture" "baseline" {
  name                     = local.architecture_name
  root_management_group_id = local.tenant_id
  location                 = var.location
}

locals {
  mgmt = module.names.management
  conn = module.names.connectivity

  # ALZ Library default values (alz_policy_default_values.json), pointed at the resources the
  # management and connectivity roots create (platform ADR-0080). Canary points at the same shared ones.
  policy_default_values_raw = {
    log_analytics_workspace_id                  = local.mgmt.log_analytics_workspace_id
    ama_user_assigned_managed_identity_id       = local.mgmt.ama_identity_id
    ama_user_assigned_managed_identity_name     = local.mgmt.ama_identity_name
    ama_change_tracking_data_collection_rule_id = local.mgmt.dcr_ids.change_tracking
    ama_vm_insights_data_collection_rule_id     = local.mgmt.dcr_ids.vm_insights
    ama_mdfc_sql_data_collection_rule_id        = local.mgmt.dcr_ids.defender_sql
    private_dns_zone_subscription_id            = var.subscription_ids.platform
    private_dns_zone_resource_group_name        = local.conn.dns_resource_group_name
    private_dns_zone_region                     = var.location
    resource_group_location                     = var.location
    resource_group_name_service_health_alerts   = local.mgmt.service_health_resource_group
    resource_group_name_mdfc                    = local.mgmt.defender_export_resource_group
    email_security_contact                      = var.security_contact_email
  }
  policy_default_values = { for k, v in local.policy_default_values_raw : k => jsonencode({ value = v }) }

  tag_excluded_patterns = distinct(concat(
    var.tag_policy_excluded_resource_group_patterns,
    [local.mgmt.service_health_resource_group, local.mgmt.defender_export_resource_group],
  ))

  dns_parameters = {
    dnsZoneSubscriptionId    = jsonencode({ value = var.subscription_ids.platform })
    dnsZoneResourceGroupName = jsonencode({ value = local.conn.dns_resource_group_name })
    dnsZoneRegion            = jsonencode({ value = var.location })
  }

  # Parameter changes: logical MG key => assignment name => parameter => jsonencode({ value = ... }).
  policy_parameter_mods_by_key = {
    root = {
      "Deploy-SvcHealth-BuiltIn" = {
        actionGroupResources = jsonencode({ value = {
          actionGroupEmail    = var.alert_email_addresses
          webhookServiceUri   = []
          logicappResourceId  = ""
          logicappCallbackUrl = ""
          eventHubResourceId  = []
          functionResourceId  = ""
          functionTriggerUrl  = ""
        } })
      }
      "Enforce-HC-Tags" = {
        excludedResourceGroupNamePatterns = jsonencode({ value = local.tag_excluded_patterns })
        requireEffect                     = jsonencode({ value = var.tag_policy_require_effect })
      }
    }
    # Lite pattern (platform ADR-0120, ADR-0216): connectivity and identity policies sit at Platform.
    platform = {
      # No DDoS plan in the lab: audit only (platform ADR-0042).
      "Enable-DDoS-VNET" = { effect = jsonencode({ value = "Audit" }) }
      # Bastion and the resolver inbound subnet are created by the hub module without an NSG.
      "Deny-Subnet-Without-Nsg" = {
        excludedSubnets = jsonencode({ value = [
          "GatewaySubnet", "AzureFirewallSubnet", "AzureFirewallManagementSubnet", "RouteServerSubnet",
          "AzureBastionSubnet", local.conn.subnet_names.dns_inbound,
        ] })
      }
      # The jumpbox is rebuilt from code (Tier0, platform ADR-0063): no backup vault for it.
      "Deploy-VM-Backup" = {
        exclusionTagName  = jsonencode({ value = "Backup" })
        exclusionTagValue = jsonencode({ value = ["Excluded"] })
      }
    }
    landingzones = {
      "Enable-DDoS-VNET"   = { effect = jsonencode({ value = "Audit" }) }
      "Deploy-AIC-Pvt-DNS" = local.dns_parameters
    }
    ai_platform = {
      "Deploy-AIC-Pvt-DNS" = local.dns_parameters
      # APIM logs without GatewayLlmLogs (platform ADR-0124).
      "Deploy-AIC-Diag-Apim" = { logAnalytics = jsonencode({ value = local.mgmt.log_analytics_workspace_id }) }
    }
    corp_phi = {
      "Enforce-PHI-Tag" = {
        excludedResourceGroupNamePatterns = jsonencode({ value = local.tag_excluded_patterns })
      }
    }
  }

  # The custom Foundry policy writes all three zones, so the single-zone ALZ rule is switched off
  # wherever the ALZ DNS set is assigned (platform ADR-0073, ADR-0205).
  disable_cognitive_services_dns = [{
    kind  = "policyEffect"
    value = "Disabled"
    override_selectors = [{
      kind = "policyDefinitionReferenceId"
      in   = ["DINE-Private-DNS-Azure-CognitiveServices"]
    }]
  }]
  policy_override_mods_by_key = {
    landingzones = { "Deploy-Private-DNS-Zones" = local.disable_cognitive_services_dns }
    ai_platform  = { "Deploy-Private-DNS-Zones" = local.disable_cognitive_services_dns }
  }

  policy_parameter_mods = { for k, v in local.policy_parameter_mods_by_key : local.management_groups[k] => v }
  policy_override_mods  = { for k, v in local.policy_override_mods_by_key : local.management_groups[k] => v }

  # Assignment names per management group, from the unmodified architecture.
  baseline_assignment_names = {
    for mg in data.alz_architecture.baseline.management_groups : mg.id => keys(mg.policy_assignments)
  }

  policy_assignments_to_modify = module.policy_rollout.policy_assignments_to_modify
}

module "policy_rollout" {
  source = "./modules/policy-rollout"

  assignment_names = local.baseline_assignment_names
  enforcement_mode = var.policy_enforcement_mode
  # Guardrails the tailored archetypes enforce at their own scope once the switch is on (ADR-0076).
  tailored_scopes = [local.management_groups.ai_platform, local.management_groups.corp_phi]
  parameter_mods  = local.policy_parameter_mods
  override_mods   = local.policy_override_mods
}
