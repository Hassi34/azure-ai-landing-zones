# platform/governance — production tree `zava` (platform ADR-0029, ADR-0120).

# Audit first; switch to "Default" before the AI gateway is built (platform ADR-0030, ADR-0203).
policy_enforcement_mode = "DoNotEnforce"

# sub-platform into zava-platform (ALZ lite, platform ADR-0120).
subscription_placement_enabled = true

# New subscriptions land in Landing Zones; creating management groups needs authorization (ADR-0208).
hierarchy_settings = {
  default_management_group_key             = "landingzones"
  require_authorization_for_group_creation = true
}

# Shared mailboxes only (service health). Owner to provide — see ../../README.md.
alert_email_addresses  = []
security_contact_email = "security_contact@replace_me"

# Object IDs from `terraform output` of identity/ (platform ADR-0207). Groups not listed get no roles.
persona_group_object_ids = {
  # "Platform-Owners"       = "<object-id>"
  # "Platform-Contributors" = "<object-id>"
  # "Network-Ops"           = "<object-id>"
  # "Security-Ops"          = "<object-id>"
  # "AI-Platform-Ops"       = "<object-id>"
  # "FinOps-Readers"        = "<object-id>"
  # "Auditors"              = "<object-id>"
}

# Exemptions as code (platform ADR-0032, ADR-0075). They matter once policy_enforcement_mode is "Default"
# (Deny is off under DoNotEnforce). Uncomment by PR after vending has created the gateway resource groups
# (the scope must exist) and fill in the subscription IDs from vending's definition files. Assignment names
# and reference IDs are the ALZ library's (Enforce-Guardrails-APIM / -Storage, assigned at ai_platform).
# policy_exemptions = {
#   aigw-prod-apim-sku = {
#     scope                           = "/subscriptions/<sub-aigw-prod>/resourceGroups/rg-aigw-prod-eus2-001"
#     management_group_key            = "ai_platform"
#     policy_assignment_name          = "Enforce-GR-APIM0"
#     policy_definition_reference_ids = ["Deny-Apim-Sku-Vnet"]
#     category                        = "Mitigated"
#     description                     = "APIM StandardV2 with VNet integration + private endpoint instead of a VNet-injected SKU (ai-platform ADR-0004)."
#     owner                           = "AI-Platform-Ops"
#   }
#   aigw-dev-usage-storage-shared-key = {
#     scope                           = "/subscriptions/<sub-aigw-dev>/resourceGroups/rg-aigw-dev-eus2-001"
#     management_group_key            = "ai_platform"
#     policy_assignment_name          = "Enforce-GR-Storage0"
#     policy_definition_reference_ids = ["Deny-Storage-Shared-Key"]
#     category                        = "Waiver"
#     expires_on                      = "<activation date + 90 days, RFC 3339>"
#     description                     = "Logic App Standard (usage pipeline) storage needs shared key; keyless ASE v3 path in production (platform ADR-0075)."
#     owner                           = "AI-Platform-Ops"
#   }
#   aigw-prod-usage-storage-shared-key = {
#     scope                           = "/subscriptions/<sub-aigw-prod>/resourceGroups/rg-aigw-prod-eus2-001"
#     management_group_key            = "ai_platform"
#     policy_assignment_name          = "Enforce-GR-Storage0"
#     policy_definition_reference_ids = ["Deny-Storage-Shared-Key"]
#     category                        = "Waiver"
#     expires_on                      = "<activation date + 90 days, RFC 3339>"
#     description                     = "Logic App Standard (usage pipeline) storage needs shared key; keyless ASE v3 path in production (platform ADR-0075)."
#     owner                           = "AI-Platform-Ops"
#   }
# }
