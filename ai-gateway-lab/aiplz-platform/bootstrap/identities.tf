# The pipeline identities (ADR-022): plan (read-only) and apply per repository and environment, 4 per repository
# (12 with one agent workload), all in rg-aiplz-cicd-eus2. They hold no secret: each trusts exactly one Azure DevOps
# service connection (federation.tf), in the project of its repository (ADR-047).

resource "azurerm_user_assigned_identity" "pipeline" {
  for_each = local.pipeline_identities

  name                = each.value.identity_name
  resource_group_name = azurerm_resource_group.this["cicd"].name
  location            = var.location

  tags = merge(var.extra_tags, local.base_tags, {
    workload = local.repositories[each.value.repository].tags_workload
    env      = each.value.environment
    owner    = local.persona_group_names[local.repositories[each.value.repository].owner_group]
  })
}
