# Terraform state for the landing zone's own pipelines (platform ADR-0012, ADR-0085, ADR-0254): one account
# in the landing-zone subscription, one container per environment, one key per stack chosen by the
# pipeline. Same settings as bootstrap's state accounts: Entra ID only, ZRS, versioning, soft delete.
# The public endpoint stays open (Entra-authenticated) until bootstrap phase 2 adds private endpoints in
# the DevOps spoke (platform ADR-0083).
module "state_storage" {
  source  = "Azure/avm-res-storage-storageaccount/azurerm"
  version = "0.11.0"

  name      = module.naming_state_account.storage_account
  location  = var.location
  parent_id = module.subscription.resource_group_resource_ids["state"]

  account_sku_name                = "Standard_ZRS"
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

  # Built-in role definition IDs, so no role-name lookup is needed at plan time.
  containers = {
    for env in keys(local.envs) : env => {
      name = env
      role_assignments = {
        plan = {
          role_definition_id_or_name = "/providers/Microsoft.Authorization/roleDefinitions/2a2b9908-6ea1-4ae2-8e65-a410df84e7d1" # Storage Blob Data Reader
          principal_id               = module.subscription.umi_principal_ids["${env}-plan"]
          principal_type             = "ServicePrincipal"
        }
        apply = {
          role_definition_id_or_name = "/providers/Microsoft.Authorization/roleDefinitions/ba92f5b4-2d11-453d-a403-e96b0029c9fe" # Storage Blob Data Contributor
          principal_id               = module.subscription.umi_principal_ids["${env}-apply"]
          principal_type             = "ServicePrincipal"
        }
      }
    }
  }

  tags             = module.tags_subscription.tags
  enable_telemetry = var.enable_telemetry

  depends_on = [time_sleep.resource_providers]
}

# Federated credential per identity: trusts tokens Azure DevOps issues for the matching service connection.
resource "azapi_resource" "federated_credential" {
  for_each = local.identities

  type      = "Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31"
  name      = "ado-${azuredevops_serviceendpoint_azurerm.this[each.key].service_endpoint_name}"
  parent_id = module.subscription.umi_resource_ids[each.key]

  body = {
    properties = {
      audiences = ["api://AzureADTokenExchange"]
      issuer    = azuredevops_serviceendpoint_azurerm.this[each.key].workload_identity_federation_issuer
      subject   = azuredevops_serviceendpoint_azurerm.this[each.key].workload_identity_federation_subject
    }
  }

  # Concurrent federated credential writes under one identity are not supported.
  locks = [module.subscription.umi_resource_ids[each.key]]
}
