# Windows jumpbox behind Bastion Basic (platform ADR-0040, ADR-0070, ADR-0084, ADR-0217): Windows Server
# Azure Edition (small disk), B2s-class, Entra sign-in, daily auto-shutdown, no public IP, toggleable.
# Plain azurerm resources: a single toggled VM doesn't need the AVM module's Key Vault/password plumbing.
# Free-trial note: B2s uses 2 of the subscription's regional vCPUs (platform ADR-0120).

locals {
  jumpbox_admin_groups = {
    for g in var.jumpbox.admin_group_keys : g => var.persona_group_object_ids[g]
    if contains(keys(var.persona_group_object_ids), g)
  }
}

# Local administrator for break-glass only; it lives in state and is never output. Reset it with the
# VMAccess extension if ever needed.
resource "random_password" "jumpbox" {
  count = var.enable_jumpbox ? 1 : 0

  length      = 32
  min_upper   = 2
  min_lower   = 2
  min_numeric = 2
  min_special = 2
}

resource "azurerm_network_interface" "jumpbox" {
  count = var.enable_jumpbox ? 1 : 0

  name                = "nic-${local.primary.jumpbox_name}"
  location            = local.hubs.primary.location
  resource_group_name = azurerm_resource_group.hub["primary"].name
  tags                = module.tags.tags

  ip_configuration {
    name                          = "ipconfig1"
    subnet_id                     = local.primary_subnet_ids.jumpbox
    private_ip_address_allocation = "Dynamic"
  }

  depends_on = [module.hub]
}

resource "azurerm_windows_virtual_machine" "jumpbox" {
  count = var.enable_jumpbox ? 1 : 0

  name                  = local.primary.jumpbox_name
  computer_name         = local.primary.jumpbox_computer_name
  location              = local.hubs.primary.location
  resource_group_name   = azurerm_resource_group.hub["primary"].name
  size                  = var.jumpbox.size
  admin_username        = "aicadmin"
  admin_password        = random_password.jumpbox[0].result
  network_interface_ids = [azurerm_network_interface.jumpbox[0].id]

  # Trusted launch; platform-managed patching with hotpatch (Azure Edition).
  secure_boot_enabled                                    = true
  vtpm_enabled                                           = true
  patch_mode                                             = "AutomaticByPlatform"
  hotpatching_enabled                                    = true
  bypass_platform_safety_checks_on_user_schedule_enabled = false
  encryption_at_host_enabled                             = false

  # Opt out of the ALZ VM backup policy: rebuilt from code (Tier0, platform ADR-0063).
  tags = merge(module.tags.tags, { Backup = "Excluded" })

  identity {
    type = "SystemAssigned"
  }

  os_disk {
    name                 = "osdisk-${local.primary.jumpbox_name}"
    caching              = "ReadWrite"
    storage_account_type = "StandardSSD_LRS"
  }

  source_image_reference {
    publisher = "MicrosoftWindowsServer"
    offer     = "WindowsServer"
    sku       = var.jumpbox.image_sku
    version   = "latest"
  }

  boot_diagnostics {} # managed storage, no account to run
}

resource "azurerm_virtual_machine_extension" "jumpbox_entra_login" {
  count = var.enable_jumpbox ? 1 : 0

  name                       = "AADLoginForWindows"
  virtual_machine_id         = azurerm_windows_virtual_machine.jumpbox[0].id
  publisher                  = "Microsoft.Azure.ActiveDirectory"
  type                       = "AADLoginForWindows"
  type_handler_version       = "2.0"
  auto_upgrade_minor_version = true
}

resource "azurerm_role_assignment" "jumpbox_admin_login" {
  for_each = var.enable_jumpbox ? local.jumpbox_admin_groups : {}

  scope                = azurerm_windows_virtual_machine.jumpbox[0].id
  role_definition_name = "Virtual Machine Administrator Login"
  principal_id         = each.value
  principal_type       = "Group"
}

resource "azurerm_dev_test_global_vm_shutdown_schedule" "jumpbox" {
  count = var.enable_jumpbox ? 1 : 0

  virtual_machine_id    = azurerm_windows_virtual_machine.jumpbox[0].id
  location              = local.hubs.primary.location
  enabled               = true
  daily_recurrence_time = var.jumpbox.shutdown_time
  timezone              = var.jumpbox.shutdown_zone
  tags                  = module.tags.tags

  notification_settings {
    enabled = false
  }
}
