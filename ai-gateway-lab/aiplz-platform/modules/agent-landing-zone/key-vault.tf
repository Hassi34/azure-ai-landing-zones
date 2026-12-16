# =============================================================================
# The landing zone's Key Vault (ADR-053): one per workload landing zone, holding each onboarded container agent's
# gateway key (an APIM subscription key, aiplz-gateway-key-<agent>). The key is the second factor next to the agent's
# Entra token: the gateway admits a call only with both, and only when they belong to the same onboarded caller.
#
#   who writes  aiplz-gateway-config's onboarding state, through the ARM management plane (Microsoft.KeyVault/vaults/
#               secrets), which the vault's firewall does not apply to: the pipelines run on Microsoft-hosted agents
#               outside the VNet and never reach the data plane. Its rights come from aiplz-platform/bootstrap (custom
#               role aiplz Gateway Key Writer on the landing zone's resource group), not from this module.
#   who reads   each agent, at run time, with its own identity, through this vault's private endpoint: the onboarding
#               state gives the agent's identity Key Vault Secrets User on its own secret only.
#   nobody else no key is in Terraform state, in an output or in a pipeline log; the workload team never holds a data
#               role here (its pipeline identity is Contributor: management plane only, which never returns a value).
#
# Private only: public network access off, the private endpoint in snet-pe. The endpoint has no DNS zone group: the
# zone privatelink.vaultcore.azure.net lives in the hub (aiplz-platform stacks/network), and the landing zone's
# attachment (aiplz-gateway-config stacks/landing-zone) links it to this VNet and writes this vault's record, so the
# workload team needs no right on the hub's DNS.
# =============================================================================

# tflint-ignore: azurerm_resources_missing_prevent_destroy # the full teardown (guide page 14) must remove it; purge protection below keeps a deleted vault recoverable for 7 days instead, and it holds only gateway keys that onboarding re-issues
resource "azurerm_key_vault" "this" {
  #checkov:skip=CKV2_AZURE_32:The private endpoint is azurerm_private_endpoint.key_vault below (checkov does not follow the reference).
  name                       = local.names.key_vault
  location                   = var.location
  resource_group_name        = var.resource_group_name
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  tags                       = local.tags

  public_network_access_enabled = false
  # Soft delete is always on; 7 days is the minimum. Purge protection keeps a deleted vault recoverable for those 7 days:
  # a lab rebuild within them recovers it (the azurerm default recover_soft_deleted_key_vaults), old dead keys included,
  # which the next onboarding apply overwrites.
  soft_delete_retention_days = 7
  purge_protection_enabled   = true

  network_acls {
    default_action = "Deny"
    bypass         = "None"
  }
}

resource "azurerm_private_endpoint" "key_vault" {
  name                          = local.names.key_vault_private_endpoint
  location                      = var.location
  resource_group_name           = var.resource_group_name
  subnet_id                     = azurerm_subnet.private_endpoints.id
  custom_network_interface_name = "${local.names.key_vault_private_endpoint}-nic"
  tags                          = local.tags

  private_service_connection {
    name                           = "psc-${local.names.key_vault}"
    private_connection_resource_id = azurerm_key_vault.this.id
    subresource_names              = ["vault"]
    is_manual_connection           = false
  }
}
