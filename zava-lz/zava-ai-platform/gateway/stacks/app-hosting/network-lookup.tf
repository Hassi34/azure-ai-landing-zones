# greenfield: the ASE subnet and VNet come from stacks/network, found by name.
# alz_spoke (Zava, ai-platform ADR-0101): the ASE subnet stacks/network added to the vended
#   spoke and the spoke VNet, found by name in the spoke resource group (explicit IDs still win).
# byo: explicit IDs in app-hosting.tfvars.
locals {
  lookup_rg = local.greenfield ? local.names.resource_group : local.names.network_resource_group
  by_name   = local.greenfield || var.network_mode == "alz_spoke"
}

data "azurerm_virtual_network" "greenfield" {
  count               = local.by_name && (var.ase.subnet_id == null || var.dns.vnet_link_ids == null) ? 1 : 0
  name                = local.names.virtual_network
  resource_group_name = local.lookup_rg
}

data "azurerm_subnet" "ase" {
  count                = local.by_name && var.ase.subnet_id == null ? 1 : 0
  name                 = local.names.subnet_ase
  virtual_network_name = local.names.virtual_network
  resource_group_name  = local.lookup_rg
}

locals {
  ase_subnet_id     = coalesce(var.ase.subnet_id, try(data.azurerm_subnet.ase[0].id, null), "-")
  dns_vnet_link_ids = var.dns.vnet_link_ids != null ? var.dns.vnet_link_ids : (local.by_name ? { spoke = data.azurerm_virtual_network.greenfield[0].id } : {})
}
