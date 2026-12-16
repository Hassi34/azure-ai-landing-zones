output "suffix" {
  description = "Suffix of globally unique names."
  value       = local.suffix
}

output "location_short" {
  description = "Region abbreviation used in names."
  value       = local.location_short
}

output "shared" {
  description = "Names that do not depend on the environment (state, pipeline identities' resource group)."
  value       = local.shared
}

output "private_dns_zones" {
  description = "Private DNS zone names by purpose (the same names in dev and prod; each environment has its own zones)."
  value       = local.private_dns_zones
}

output "optional_private_dns_zones" {
  description = "Zones of optional components by purpose (event_hubs: the usage pipeline, ADR-051); the network stack creates one only when its switch is on."
  value       = local.optional_private_dns_zones
}

output "platform" {
  description = "AI platform names for the environment (null when environment is null)."
  value       = local.platform
}

output "landing_zone" {
  description = "Names of the agent landing zone of workload_code in the environment, one per workload (ADR-052); null when either is null."
  value       = local.landing_zone
}

output "gateway_access" {
  description = "Per-agent gateway access names (ADR-053): product_prefix and subscription_prefix (APIM product and subscription aiplz-<agent>), gateway_key_name_prefix (the agent's key in its landing zone's Key Vault, aiplz-gateway-key-<agent>) and key_header, the request header that carries the key (api-key)."
  value       = local.gateway_access
}

output "agents" {
  description = "Per agent code of agent_codes: container_app, test_job, identity (a container agent's) and foundry_project (a Foundry agent's) in the environment; empty without workload_code or environment."
  value       = local.agents
}

output "pipelines" {
  description = "Per repository: plan/apply identity, service connection and Azure DevOps environment names (null when environment is null)."
  value       = local.pipelines
}
