output "names" {
  description = "Hyphenated names keyed by resource type, e.g. names.resource_group = rg-hub-eus2-001."
  value       = { for type, abbreviation in local.abbreviations : type => "${abbreviation}-${local.base}" }
}

output "storage_account" {
  description = "Storage account name: st + compacted workload/environment/region (max 20 chars) + 4-char suffix."
  value       = "${substr("st${local.compact}", 0, 20)}${local.suffix}"
}

output "key_vault" {
  description = "Key Vault name: kv-<workload>[-<env>]-<region> (max 19 chars) + -<suffix>."
  value       = "${trimsuffix(substr("kv-${join("-", compact([var.workload, var.environment, local.region]))}", 0, 19), "-")}-${local.suffix}"
}

output "region_code" {
  description = "Short region code."
  value       = local.region
}

output "suffix" {
  description = "Deterministic 4-character suffix."
  value       = local.suffix
}
