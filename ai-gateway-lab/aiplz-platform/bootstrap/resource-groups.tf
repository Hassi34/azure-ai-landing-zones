# Resource groups for every stack and landing zone (brief §5.1). Pipelines get rights on these, never on the
# subscription as a whole (except the read-only and governance rights of ADR-030).

resource "azurerm_resource_group" "this" {
  for_each = local.resource_groups

  name     = each.value.name
  location = var.location
  tags     = each.value.tags
}

# The hub network resource group of each environment also holds the environment's on/off switch: the tag
# lab-state (ADR-029). Bootstrap creates both environments down; from then on only the platform apply identity
# writes the tag (lab-up sets it up first, lab-down sets it down last), so Terraform must not reset it.
resource "azurerm_resource_group" "network" {
  for_each = toset(local.environments)

  name     = local.platform_names[each.key].resource_groups.network
  location = var.location
  tags     = merge(local.platform_tags[each.key], { (local.platform_names[each.key].lab_state_tag) = "down" })

  lifecycle {
    ignore_changes = [tags["lab-state"]]
  }
}
