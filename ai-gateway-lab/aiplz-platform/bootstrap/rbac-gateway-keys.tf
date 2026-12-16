# Gateway keys (ADR-053): APIM products and subscription keys on top of Entra identity. Each onboarded agent's key is
# written by aiplz-gateway-config's onboarding state into its workload landing zone's Key Vault (a container agent) or
# into its Foundry project's gateway connection (a Foundry agent), so the gateway-config apply identity needs narrow
# rights on every workload's resource group. They are granted here, once per workload, and never by the landing zone
# template: a workload team's own delegation (delegable_roles.agent) can never hand them to anyone.
#
#   aiplz Gateway Key Writer      custom role: write (never read the value of) the Key Vault secrets and the Foundry
#                                 project connections of the workload. Key Vault secrets go through the ARM management
#                                 plane, which the vault's firewall does not apply to (learn.microsoft.com/azure/
#                                 key-vault/general/network-security), and which never returns a secret's value.
#   RBAC Administrator            limited by ABAC to Key Vault Secrets User (delegation_conditions.gwcfg_workload): the
#                                 onboarding state gives an agent's identity read access to its own secret only.
#   aiplz Deleted Key Vault Reader  for each workload's apply identity, at subscription scope (the only scope of
#                                 deleted vaults): azurerm looks for a soft-deleted vault of the same name before it
#                                 creates one and recovers it (purge protection keeps a deleted vault for 7 days, so a
#                                 lab rebuild within them recovers it).
# APIM rights need nothing new: the platform's gateway stack already gives gateway-config's apply identity API Management
# Service Contributor (products, subscriptions, listSecrets, regenerate), and the plan role lists APIM secrets.

resource "azurerm_role_definition" "gateway_key_writer" {
  name        = "aiplz Gateway Key Writer"
  scope       = local.subscription_scope
  description = "aiplz-gateway-config apply identity on a workload's resource group: writes each onboarded agent's gateway key into the landing zone's Key Vault (ARM management plane) or its Foundry project's gateway connection; reads no secret value (aiplz-platform/bootstrap, ADR-053)."

  permissions {
    actions = [
      "Microsoft.KeyVault/vaults/read",
      "Microsoft.KeyVault/vaults/secrets/read",
      "Microsoft.KeyVault/vaults/secrets/write",
      "Microsoft.CognitiveServices/accounts/read",
      "Microsoft.CognitiveServices/accounts/projects/read",
      "Microsoft.CognitiveServices/accounts/projects/connections/read",
      "Microsoft.CognitiveServices/accounts/projects/connections/write",
      "Microsoft.CognitiveServices/accounts/projects/connections/delete",
    ]
    not_actions = []
  }

  assignable_scopes = [local.subscription_scope]
}

resource "azurerm_role_definition" "deleted_key_vault_reader" {
  name        = "aiplz Deleted Key Vault Reader"
  scope       = local.subscription_scope
  description = "A workload's apply identity: finds a soft-deleted Key Vault of its landing zone so azurerm recovers it instead of failing (aiplz-platform/bootstrap, ADR-053)."

  permissions {
    actions     = ["Microsoft.KeyVault/locations/deletedVaults/read"]
    not_actions = []
  }

  assignable_scopes = [local.subscription_scope]
}

locals {
  # Key: gwcfg-apply-<env>/gateway-key-writer/agent-<code>-<env>.
  gateway_key_writer_scopes = merge([
    for env in local.environments : {
      for code in keys(local.workloads) : "gwcfg-apply-${env}/gateway-key-writer/agent-${code}-${env}" => {
        identity = "gwcfg-apply-${env}", scope = local.resource_group_ids["agent-${code}-${env}"], workload = code
      }
    }
  ]...)

  # Key: agent-<code>-apply-<env>/deleted-key-vault-reader/subscription.
  deleted_key_vault_reader_identities = merge([
    for env in local.environments : {
      for code in keys(local.workloads) : "agent-${code}-apply-${env}/deleted-key-vault-reader/subscription" => {
        identity = "agent-${code}-apply-${env}"
      }
    }
  ]...)
}

resource "azurerm_role_assignment" "gateway_key_writer" {
  for_each = local.gateway_key_writer_scopes

  scope                            = each.value.scope
  role_definition_id               = azurerm_role_definition.gateway_key_writer.role_definition_resource_id
  principal_id                     = azurerm_user_assigned_identity.pipeline[each.value.identity].principal_id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
  description                      = "${local.pipeline_identities[each.value.identity].service_connection_name}: gateway keys of workload ${each.value.workload} (aiplz-platform/bootstrap, ADR-053)"
}

resource "azurerm_role_assignment" "deleted_key_vault_reader" {
  for_each = local.deleted_key_vault_reader_identities

  scope                            = local.subscription_scope
  role_definition_id               = azurerm_role_definition.deleted_key_vault_reader.role_definition_resource_id
  principal_id                     = azurerm_user_assigned_identity.pipeline[each.value.identity].principal_id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
  description                      = "${local.pipeline_identities[each.value.identity].service_connection_name}: recovers its landing zone's soft-deleted Key Vault (aiplz-platform/bootstrap, ADR-053)"
}
