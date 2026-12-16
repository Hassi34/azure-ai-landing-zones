# Vending — canary (develop branch, no approval). Committed environment values, no secrets
# (platform ADR-0117). Landing zones: one file each in ./landing-zones (platform ADR-0251).

environment = "canary"
tenant_id   = "11111111-1111-4111-8111-111111111111"
location    = "eastus2"

azure_devops = {
  organization_name = "<azure-devops-organization>" # TODO(owner): same value as bootstrap's azure_devops_organization_name
  project_name      = "zava"
  # Canary landing zones have no prod environment, so no approvers (platform ADR-0099).
  approvers = [] # canary environments have no approval
}

# Platform-Owners / FinOps-Readers mailbox for budget and anomaly alerts (platform ADR-0062, ADR-0256).
cost_alert_emails = ["john.doe@contoso.com"]

# Defaults, shown for reference — names come from platform/names (platform ADR-0080, ADR-0253):
# hub = {
#   subscription_name                = "sub-platform"
#   resource_group_name              = "rg-hub-eus2-001"
#   virtual_network_name             = "vnet-hub-eus2-001"
#   firewall_subnet_name             = "AzureFirewallSubnet" # firewall = 4th address (10.100.0.4)
#   dns_resolver_inbound_subnet_name = "snet-hub-dns-in"     # resolver = 4th address (10.100.0.228)
# }
# ip_pools = {
#   resource_group_name  = "rg-hub-eus2-001"
#   network_manager_name = "vnm-hub-eus2-001"
#   pools                = { non-prod = "ipam-nonprod-eus2", prod = "ipam-prod-eus2" }
# }
# enable_telemetry = true
