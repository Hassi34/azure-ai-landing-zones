# platform/connectivity — hub, firewall, DNS, Bastion, jumpbox, AMPLS, AVNM (prod only, ADR-0202).

# Lab toggles (platform ADR-0059, ADR-0220); the lab on/off pipeline overrides them.
enable_firewall     = true  # Basic, ~USD 290/month + data — spokes have no egress while off
enable_dns_resolver = true  # inbound endpoint only (ADR-0215)
enable_bastion      = false # Basic, switch on with the jumpbox when needed
enable_jumpbox      = false # B2s; uses 2 of the free trial's regional vCPUs (ADR-0217)

# Central US is designed but off (platform ADR-0022).
hubs = {
  primary   = { enabled = true, location = "eastus2", address_space = "10.100.0.0/22", region_address_space = "10.100.0.0/16" }
  secondary = { enabled = false, location = "centralus", address_space = "10.101.0.0/22", region_address_space = "10.101.0.0/16" }
}

# Open until every workspace and Application Insights resource has joined, then ingestion PrivateOnly.
ampls_access_modes = { ingestion = "Open", query = "Open" }

# Bootstrap's management group contributor role carries Microsoft.Network/register/action (platform ADR-0121).
register_network_provider_on_management_groups = true

# Object IDs from identity/ for Entra sign-in to the jumpbox.
persona_group_object_ids = {}
