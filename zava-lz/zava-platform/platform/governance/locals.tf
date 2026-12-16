data "azapi_client_config" "current" {}

module "names" {
  source = "../names"

  location = var.location
  subscription_ids = {
    management   = var.subscription_ids.platform
    connectivity = var.subscription_ids.platform
  }
}

locals {
  is_canary         = var.environment == "canary"
  suffix            = local.is_canary ? "-canary" : ""
  architecture_name = local.is_canary ? "zava_canary" : "zava"
  tenant_id         = data.azapi_client_config.current.tenant_id
  mg_prefix         = "/providers/Microsoft.Management/managementGroups/"

  # Logical key => management group ID (platform ADR-0029, ADR-0068, ADR-0120 lite layout). Must match
  # the architecture file.
  management_groups = {
    root           = "zava${local.suffix}"
    platform       = "zava-platform${local.suffix}"
    ai_platform    = "zava-ai-platform${local.suffix}"
    landingzones   = "zava-landingzones${local.suffix}"
    corp           = "zava-corp${local.suffix}"
    corp_phi       = "zava-corp-phi${local.suffix}"
    online         = "zava-online${local.suffix}"
    sandbox        = "zava-sandbox${local.suffix}"
    decommissioned = "zava-decommissioned${local.suffix}"
  }

  management_group_resource_ids = { for k, v in local.management_groups : k => "${local.mg_prefix}${v}" }

  # The architecture file the alz provider reads; the tests compare its IDs with the map above.
  architecture_file = yamldecode(file("${path.module}/lib/architecture_definitions/${local.architecture_name}.alz_architecture_definition.yaml"))
  architecture_ids  = toset([for mg in local.architecture_file.management_groups : mg.id])

  # sub-platform into the Platform group (prod only, platform ADR-0120).
  subscription_placement = var.subscription_placement_enabled ? {
    platform = {
      subscription_id       = var.subscription_ids.platform
      management_group_name = local.management_groups.platform
    }
  } : {}

  hierarchy_settings = var.hierarchy_settings == null ? null : {
    default_management_group_name            = local.management_groups[var.hierarchy_settings.default_management_group_key]
    require_authorization_for_group_creation = var.hierarchy_settings.require_authorization_for_group_creation
  }
}
