# Terraform state for every repository (ADR-011): one account, Entra ID only, one container per repository (each
# agent team's tfstate-agent-<code>, ADR-047) plus the bootstrap's own. Settings follow AI Citadel's bootstrap
# (citadel.md §7).

resource "azurerm_storage_account" "state" {
  #checkov:skip=CKV_AZURE_35:Lab compromise "Terraform state" (ADR-013): Microsoft-hosted agents have no fixed addresses, so the network rule allows all; access needs an Entra token and a blob data role.
  #checkov:skip=CKV_AZURE_59:Lab compromise "Terraform state" (ADR-013): public endpoint for Microsoft-hosted agents; shared keys are off.
  #checkov:skip=CKV2_AZURE_33:Lab compromise "Terraform state" (ADR-013): no private endpoint, the hosted agents run outside the VNet.
  #checkov:skip=CKV2_AZURE_1:Platform-managed encryption keys plus infrastructure encryption; a customer-managed key needs a Key Vault the keyless lab does not have (lab compromise "Secrets").
  #checkov:skip=CKV_AZURE_33:No queue service is used; Storage Analytics queue logging does not apply.
  #checkov:skip=CKV2_AZURE_41:Shared keys are off, so no SAS can be signed; a SAS expiration policy has nothing to govern.
  #checkov:skip=CKV_AZURE_206:Zone-redundant (ZRS) with versioning and soft delete; the single-region lab (ADR-003) does not pay for geo-replication.
  name                = local.shared_names.state_storage_account
  resource_group_name = azurerm_resource_group.this["tfstate"].name
  location            = var.location

  account_kind             = "StorageV2"
  account_tier             = "Standard"
  account_replication_type = "ZRS"
  access_tier              = "Hot"

  shared_access_key_enabled         = false
  default_to_oauth_authentication   = true
  infrastructure_encryption_enabled = true
  https_traffic_only_enabled        = true
  min_tls_version                   = "TLS1_2"
  allow_nested_items_to_be_public   = false
  cross_tenant_replication_enabled  = false
  local_user_enabled                = false
  sftp_enabled                      = false
  is_hns_enabled                    = false
  public_network_access             = "Enabled"

  network_rules {
    default_action = "Allow"
    bypass         = ["AzureServices"]
  }

  blob_properties {
    versioning_enabled = true

    delete_retention_policy {
      days = var.state_retention_days
    }

    container_delete_retention_policy {
      days = var.state_retention_days
    }
  }

  tags = local.platform_tags["shared"]

  # Every repository's state lives here. Full teardown (guide page 14) removes this block on purpose, last.
  lifecycle {
    prevent_destroy = true
  }
}

resource "azurerm_storage_container" "state" {
  #checkov:skip=CKV2_AZURE_21:Blob read logging needs a diagnostic setting to a workspace that is created later by the monitoring stack; state access is already Entra-only and per-container.
  for_each = local.state_containers

  name                  = each.value
  storage_account_id    = azurerm_storage_account.state.id
  container_access_type = "private"

  lifecycle {
    prevent_destroy = true
  }
}
