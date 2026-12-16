output "app" {
  description = "App name (= onboarding file name)."
  value       = local.app_from_file
}

output "offboarding" {
  description = "True when the onboarding file is gone and this state is being emptied."
  value       = !local.file_present
}

output "kind" {
  description = "The app's onboarding kind: app (a container agent in a landing zone, /openai) or foundry-project (no network, /foundry/openai; ADR-050). Null when offboarding."
  value       = local.file_present ? local.doc.kind : null
}

output "landing_zone" {
  description = "The landing zone the agent names (its workload code; ADR-052): attached by stacks/landing-zone, never by this state. Null when offboarding or for a foundry-project without one."
  value       = local.file_present ? local.doc.landing_zone : null
}

output "fragment_name" {
  description = "Fragment the apis stack's caller registry includes (null when offboarding)."
  value       = one(module.app[*].fragment_name)
}

output "data_protection" {
  description = "The app's effective data protection: data_classification and the pii_mode it decides (or the app chose), extra_categories, log_content (null when offboarding)."
  value       = one(module.app[*].data_protection)
}

output "fragment_xml" {
  description = "The rendered app-<app> fragment (null when offboarding)."
  value       = one(module.app[*].fragment_xml)
}

output "gateway_access" {
  description = "The agent's gateway access (ADR-053; null when offboarding): product and subscription (aiplz-<app>), where the key is delivered (the Key Vault secret's ID for kind app, the gateway connection's ID for kind foundry-project), the key header, rotation days and key generation. Never the key."
  value       = one(module.app[*].gateway_access)
}
