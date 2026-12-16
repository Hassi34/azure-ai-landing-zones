data "azuread_client_config" "current" {}

data "azuread_users" "members" {
  count = length(local.member_upns) == 0 ? 0 : 1

  user_principal_names = local.member_upns
  ignore_missing       = false
}

# Security groups, not mail-enabled, not role-assignable (role-assignable groups need P1) — ADR-0105.
# The pipeline identity creates and owns them; membership comes from the tfvars (ADR-0106).
resource "azuread_group" "persona" {
  for_each = local.personas

  display_name            = each.key
  description             = each.value
  security_enabled        = true
  mail_enabled            = false
  prevent_duplicate_names = true

  owners  = [data.azuread_client_config.current.object_id]
  members = [for upn in lookup(var.group_members, each.key, []) : local.user_object_ids[lower(upn)]]
}
