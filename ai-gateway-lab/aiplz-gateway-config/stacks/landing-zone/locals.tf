locals {
  # ------------------------------------------------------------------ the landing-zone file
  file_present   = fileexists(var.landing_zone_file)
  name_from_file = trimsuffix(basename(var.landing_zone_file), ".yaml")
  raw            = local.file_present ? try(yamldecode(file(var.landing_zone_file)), null) : null
  is_mapping     = can(keys(local.raw))

  # Read defensively: a broken file must report through the contract preconditions, not as an evaluation error.
  doc = {
    landing_zone  = try(tostring(local.raw.landing_zone), "")
    env           = try(tostring(local.raw.env), "")
    owner_group   = try(tostring(local.raw.owner_group), "")
    data_boundary = try(tostring(local.raw.data_boundary), "")
    vnet_id       = try(tostring(local.raw.network.vnet_id), "")
  }

  vnet_id_pattern = "^/subscriptions/([0-9a-fA-F-]{36})/resourceGroups/([^/]+)/providers/Microsoft\\.Network/virtualNetworks/([^/]+)$"
  vnet_id_parts   = try(regex(local.vnet_id_pattern, local.doc.vnet_id), ["", "", ""])
  vnet = {
    subscription_id     = local.vnet_id_parts[0]
    resource_group_name = local.vnet_id_parts[1]
    name                = local.vnet_id_parts[2]
  }

  # The other landing-zone files of the environment (this stack sees one file; the duplicate rule needs its siblings).
  landing_zone_dir = dirname(var.landing_zone_file)
  siblings = {
    for f in fileset(local.landing_zone_dir, "*.yaml") : trimsuffix(f, ".yaml") => try(lower(tostring(yamldecode(file("${local.landing_zone_dir}/${f}")).network.vnet_id)), "")
    if trimsuffix(f, ".yaml") != local.name_from_file
  }
  same_vnet = sort([for name, vnet_id in local.siblings : name if vnet_id != "" && vnet_id == lower(local.doc.vnet_id)])

  # ------------------------------------------------------------------ the contract (onboarding/landing-zone.schema.json)
  contract = {
    mapping       = local.is_mapping
    known_keys    = length(setsubtract(try(keys(local.raw), []), ["landing_zone", "env", "owner_group", "data_boundary", "network"])) == 0 && length(setsubtract(try(keys(local.raw.network), []), ["vnet_id"])) == 0
    name          = can(regex("^[a-z][a-z0-9]{1,5}$", local.name_from_file)) && local.doc.landing_zone == local.name_from_file
    env_is_folder = local.doc.env == var.environment && basename(dirname(local.landing_zone_dir)) == var.environment
    owner_group   = can(regex("^grp-[a-z0-9]+(-[a-z0-9]+)*$", local.doc.owner_group))
    data_boundary = contains(["phi", "non-phi"], local.doc.data_boundary)
    vnet_id       = can(regex(local.vnet_id_pattern, local.doc.vnet_id)) && lower(local.vnet.subscription_id) == lower(var.subscription_id)
    unique_vnet   = length(local.same_vnet) == 0
  }
  contract_ok = local.file_present && alltrue(values(local.contract))

  # Attach only a valid file; a missing file is an offboarding and plans the removal of everything below.
  attach = local.contract_ok

  # The landing zone's names (null for an invalid or missing file, which attaches nothing).
  landing_zone_names = module.landing_zone_naming.landing_zone
}
