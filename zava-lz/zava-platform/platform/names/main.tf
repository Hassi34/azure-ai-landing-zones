# Deterministic names and resource IDs of everything the platform layer creates (platform ADR-0080,
# ADR-0020, ADR-0058, ADR-0081). The three platform roots (governance, management, connectivity) and
# their tests all read names from here, so a policy parameter in governance always points at the
# resource that management or connectivity actually creates. No providers, no resources.
#
# Abbreviations follow the Cloud Adoption Framework through ../../modules/naming; where that module has
# no abbreviation yet (firewall, bastion, ...), the CAF abbreviation is applied here to the same
# `<workload>-<region>-<nnn>` base (listed in ../README.md as a candidate for the shared module).

terraform {
  required_version = "~> 1.14"
}

variable "location" {
  type        = string
  description = "Region of the names (eastus2 or centralus)."
  default     = "eastus2"
}

variable "subscription_ids" {
  type = object({
    management   = string
    connectivity = string
  })
  description = "Subscriptions that host management and connectivity resources (may be the same ID)."
}

module "hub" {
  source = "../../modules/naming"

  workload = "hub"
  location = var.location
}

module "hub_dns" {
  source = "../../modules/naming"

  workload = "hub-dns"
  location = var.location
}

module "mgmt" {
  source = "../../modules/naming"

  workload = "mgmt"
  location = var.location
}

locals {
  region = module.hub.region_code

  # <workload>-<region>-<nnn>, e.g. hub-eus2-001
  hub_base  = trimprefix(module.hub.names.resource_group, "rg-")
  mgmt_base = trimprefix(module.mgmt.names.resource_group, "rg-")

  hub_rg      = module.hub.names.resource_group     # rg-hub-eus2-001
  hub_dns_rg  = module.hub_dns.names.resource_group # rg-hub-dns-eus2-001
  mgmt_rg     = module.mgmt.names.resource_group    # rg-mgmt-eus2-001
  hub_rg_id   = "/subscriptions/${var.subscription_ids.connectivity}/resourceGroups/${local.hub_rg}"
  dns_rg_id   = "/subscriptions/${var.subscription_ids.connectivity}/resourceGroups/${local.hub_dns_rg}"
  mgmt_rg_id  = "/subscriptions/${var.subscription_ids.management}/resourceGroups/${local.mgmt_rg}"
  law_name    = module.mgmt.names.log_analytics_workspace # log-mgmt-eus2-001
  ama_id_name = "id-mgmt-ama-${local.region}-001"

  dcr = {
    change_tracking = "dcr-mgmt-changetracking-${local.region}-001"
    vm_insights     = "dcr-mgmt-vminsights-${local.region}-001"
    defender_sql    = "dcr-mgmt-defendersql-${local.region}-001"
  }
}

output "region_code" {
  description = "Short region code (eus2, cus)."
  value       = local.region
}

output "management" {
  description = "Management subscription names and IDs (avm-ptn-alz-management)."
  value = {
    resource_group_name            = local.mgmt_rg
    resource_group_id              = local.mgmt_rg_id
    log_analytics_workspace_name   = local.law_name
    log_analytics_workspace_id     = "${local.mgmt_rg_id}/providers/Microsoft.OperationalInsights/workspaces/${local.law_name}"
    ama_identity_name              = local.ama_id_name
    ama_identity_id                = "${local.mgmt_rg_id}/providers/Microsoft.ManagedIdentity/userAssignedIdentities/${local.ama_id_name}"
    dcr_names                      = local.dcr
    dcr_ids                        = { for k, v in local.dcr : k => "${local.mgmt_rg_id}/providers/Microsoft.Insights/dataCollectionRules/${v}" }
    action_group_name              = "ag-${local.mgmt_base}"
    action_group_id                = "${local.mgmt_rg_id}/providers/Microsoft.Insights/actionGroups/ag-${local.mgmt_base}"
    action_group_short_name        = "aic-platform"
    alerts_prefix                  = "ar-${local.mgmt_base}"
    service_health_resource_group  = "rg-svchealth-${local.region}-001"
    defender_export_resource_group = "rg-mdfc-export-${local.region}-001"
  }
}

output "connectivity" {
  description = "Connectivity subscription names and IDs (hub, firewall, DNS, Bastion, jumpbox, AMPLS, AVNM)."
  value = {
    resource_group_name          = local.hub_rg
    resource_group_id            = local.hub_rg_id
    dns_resource_group_name      = local.hub_dns_rg
    dns_resource_group_id        = local.dns_rg_id
    virtual_network_name         = module.hub.names.virtual_network # vnet-hub-eus2-001
    virtual_network_id           = "${local.hub_rg_id}/providers/Microsoft.Network/virtualNetworks/${module.hub.names.virtual_network}"
    firewall_name                = "afw-${local.hub_base}"
    firewall_policy_name         = "afwp-${local.hub_base}"
    firewall_public_ip_name      = "pip-afw-${local.hub_base}"
    firewall_mgmt_public_ip_name = "pip-afw-mgmt-${local.hub_base}"
    route_table_firewall_name    = "rt-afw-${local.hub_base}"
    route_table_subnets_name     = module.hub.names.route_table # rt-hub-eus2-001
    bastion_name                 = "bas-${local.hub_base}"
    bastion_public_ip_name       = "pip-bas-${local.hub_base}"
    dns_resolver_name            = "dnspr-${local.hub_base}"
    network_manager_name         = "vnm-${local.hub_base}"
    network_manager_id           = "${local.hub_rg_id}/providers/Microsoft.Network/networkManagers/vnm-${local.hub_base}"
    ipam_pool_names = {
      root     = "ipam-${local.region}"
      platform = "ipam-platform-${local.region}"
      nonprod  = "ipam-nonprod-${local.region}"
      prod     = "ipam-prod-${local.region}"
    }
    ampls_name                  = "ampls-${local.hub_base}"
    ampls_private_endpoint_name = "pep-ampls-${local.hub_base}"
    jumpbox_name                = "vm-jump-${local.hub_base}"
    jumpbox_computer_name       = "jump-${local.region}-001"
    jumpbox_nsg_name            = "nsg-jump-${local.hub_base}"
    private_endpoint_nsg_name   = "nsg-pep-${local.hub_base}"
    alerts_prefix               = "ar-${local.hub_base}"
    subnet_names = {
      firewall            = "AzureFirewallSubnet"
      firewall_management = "AzureFirewallManagementSubnet"
      bastion             = "AzureBastionSubnet"
      gateway             = "GatewaySubnet"
      dns_inbound         = "snet-hub-dns-in"
      dns_outbound        = "snet-hub-dns-out"
      jumpbox             = "snet-hub-jumpbox"
      private_endpoints   = "snet-hub-pep"
    }
  }
}

# Custom roles other roots assign by ID without a lookup (platform ADR-0123). The GUIDs are fixed: governance
# and connectivity create the roles with them; vending assigns them.
output "custom_roles" {
  description = "Names and fixed GUIDs of custom roles shared across roots."
  value = {
    landing_zone_plan_reader = {
      prod   = { name = "Zava Landing Zone Plan Reader", guid = uuidv5("url", "https://contoso.com/roles/landing-zone-plan-reader") }
      canary = { name = "Zava Landing Zone Plan Reader (canary)", guid = uuidv5("url", "https://contoso.com/roles/landing-zone-plan-reader/canary") }
    }
    ampls_scoped_resource_contributor = {
      name = "Zava AMPLS Scoped Resource Contributor"
      guid = uuidv5("url", "https://contoso.com/roles/ampls-scoped-resource-contributor")
    }
  }
}
