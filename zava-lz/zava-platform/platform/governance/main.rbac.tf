# Standing persona roles on management groups (platform ADR-0052, ADR-0053, ADR-0207).

locals {
  # alz:<name> => the ALZ custom role created at the intermediate root by module.alz.
  alz_role_ids = {
    for k, v in module.alz.role_definition_resource_ids :
    element(split("/", k), length(split("/", k)) - 1) => v
    if startswith(k, "${local.management_groups.root}/")
  }

  persona_assignments = {
    for k, v in var.persona_role_assignments : k => merge(v, {
      principal_id = var.persona_group_object_ids[v.group]
      scope        = local.management_group_resource_ids[v.management_group]
      alz_role     = startswith(v.role, "alz:") ? trimprefix(v.role, "alz:") : null
    }) if contains(keys(var.persona_group_object_ids), v.group)
  }
}

resource "azurerm_role_assignment" "persona" {
  for_each = local.persona_assignments

  scope                = each.value.scope
  role_definition_name = each.value.alz_role == null ? each.value.role : null
  role_definition_id   = each.value.alz_role == null ? null : local.alz_role_ids[each.value.alz_role]
  principal_id         = each.value.principal_id
  principal_type       = "Group"
  description          = "Persona ${each.value.group} (platform ADR-0053)."

  depends_on = [module.alz]
}

# The DNS policies' rights on the central zones are granted by ../connectivity, which creates the zones
# after this root has run (platform ADR-0205).
