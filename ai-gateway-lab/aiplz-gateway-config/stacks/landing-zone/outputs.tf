output "landing_zone" {
  description = "The landing zone's workload code (= file name)."
  value       = local.name_from_file
}

output "offboarding" {
  description = "True when the landing-zone file is gone and this state is being emptied."
  value       = !local.file_present
}

output "data_boundary" {
  description = "Which side of the PHI boundary the landing zone is on (phi or non-phi, ADR-052); null when offboarding."
  value       = local.file_present ? local.doc.data_boundary : null
}

output "owner_group" {
  description = "The workload's owner group, which every agent file naming this landing zone must repeat (ADR-052); null when offboarding."
  value       = local.file_present ? local.doc.owner_group : null
}

output "vnet_id" {
  description = "The attached VNet (null when offboarding or for an invalid file)."
  value       = local.attach ? local.doc.vnet_id : null
}

output "peering_ids" {
  description = "Hub-to-landing-zone and landing-zone-to-hub peering IDs (null when offboarding)."
  value       = one(module.attachment[*].peering_ids)
}

output "dns_zone_link_id" {
  description = "ID of the landing zone VNet's link to privatelink.azure-api.net (null when offboarding)."
  value       = one(module.attachment[*].dns_zone_link_id)
}

output "key_vault_dns" {
  description = "The landing zone VNet's link to privatelink.vaultcore.azure.net and its Key Vault's record there (ADR-053; null when offboarding)."
  value       = one(module.attachment[*].key_vault_dns)
}

output "names" {
  description = "Names of the peerings and the DNS link (null when offboarding)."
  value       = one(module.attachment[*].names)
}
