data "azurerm_client_config" "current" {}

resource "azurerm_resource_group" "state" {
  for_each = local.state_layers

  name     = module.naming_state[each.key].names.resource_group
  location = var.location
  tags     = module.tags_state.tags
}

# One state account per layer (platform ADR-0012, ADR-0092): Entra ID auth only, versioning and soft
# delete. Phase 1 keeps the public endpoint open (Entra-authenticated) until phase 2 adds private
# endpoints in the DevOps spoke (platform ADR-0083, ADR-0094).
module "state_storage" {
  source   = "Azure/avm-res-storage-storageaccount/azurerm"
  version  = "0.11.0"
  for_each = local.state_layers

  name      = module.naming_state_account[each.key].storage_account
  location  = var.location
  parent_id = azurerm_resource_group.state[each.key].id

  account_tier                    = "Standard"
  account_replication_type        = "ZRS"
  shared_access_key_enabled       = false
  default_to_oauth_authentication = true
  allow_nested_items_to_be_public = false
  min_tls_version                 = "TLS1_2"

  public_network_access_enabled = true
  network_rules = {
    default_action = "Allow"
    bypass         = ["AzureServices"]
  }

  blob_properties = {
    versioning_enabled = true
    delete_retention_policy = {
      enabled = true
      days    = var.state_soft_delete_days
    }
    container_delete_retention_policy = {
      enabled = true
      days    = var.state_soft_delete_days
    }
  }

  containers = each.key == "bootstrap" ? {
    bootstrap = {
      name = "bootstrap"
      # The operator running bootstrap owns its state.
      role_assignments = {
        operator = {
          role_definition_id_or_name = "Storage Blob Data Contributor"
          principal_id               = data.azurerm_client_config.current.object_id
        }
      }
    }
    } : {
    for env in local.layers[each.key] : env => {
      name = env
      role_assignments = merge({
        plan = {
          role_definition_id_or_name = "Storage Blob Data Reader"
          principal_id               = module.identity["${each.key}-${env}-plan"].principal_id
          principal_type             = "ServicePrincipal"
        }
        apply = {
          role_definition_id_or_name = "Storage Blob Data Contributor"
          principal_id               = module.identity["${each.key}-${env}-apply"].principal_id
          principal_type             = "ServicePrincipal"
        }
        },
        # The administrator runs identity/assignments locally; its state sits in this container
        # (platform ADR-0112).
        each.key == "identity" ? {
          operator = {
            role_definition_id_or_name = "Storage Blob Data Contributor"
            principal_id               = data.azurerm_client_config.current.object_id
          }
      } : {})
    }
  }

  tags             = module.tags_state.tags
  enable_telemetry = var.enable_telemetry
}
