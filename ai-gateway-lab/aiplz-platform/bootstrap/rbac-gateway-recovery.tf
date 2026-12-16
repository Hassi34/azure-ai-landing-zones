# Gateway recovery (ADR-035): lab-down destroys each environment's gateway every night, and API Management keeps a
# deleted service soft-deleted for 48 hours. The gateway stack sets recover_soft_deleted = true, so the next lab-up
# should restore the service instead of failing on its name. Before it creates the gateway, azurerm looks the name up
# among the deleted services; deleted services exist only at subscription scope, and when that lookup is refused (403)
# azurerm skips the recovery silently and the create fails with 409 ServiceAlreadyExistsInSoftDeletedState (the first
# lab-up after a lab-down did). So each environment's platform apply identity may read deleted API Management services
# at subscription scope, and nothing else; after the restore azurerm applies the whole configuration again.
#
#   aiplz Deleted API Management Reader  custom role, one action: Microsoft.ApiManagement/locations/deletedservices/read
#
# Purging on destroy (purge_soft_delete_on_destroy) would need .../deletedservices/delete as well and stays off.
resource "azurerm_role_definition" "deleted_api_management_reader" {
  name        = "aiplz Deleted API Management Reader"
  scope       = local.subscription_scope
  description = "A platform apply identity: finds its environment's soft-deleted API Management service so azurerm recovers it at lab-up instead of failing (aiplz-platform/bootstrap, ADR-035)."
  permissions {
    actions     = ["Microsoft.ApiManagement/locations/deletedservices/read"]
    not_actions = []
  }
  assignable_scopes = [local.subscription_scope]
}

locals {
  # Key: platform-apply-<env>/deleted-api-management-reader/subscription.
  deleted_api_management_reader_identities = {
    for env in local.environments : "platform-apply-${env}/deleted-api-management-reader/subscription" => {
      identity = "platform-apply-${env}"
    }
  }
}

resource "azurerm_role_assignment" "deleted_api_management_reader" {
  for_each = local.deleted_api_management_reader_identities

  scope                            = local.subscription_scope
  role_definition_id               = azurerm_role_definition.deleted_api_management_reader.role_definition_resource_id
  principal_id                     = azurerm_user_assigned_identity.pipeline[each.value.identity].principal_id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
  description                      = "${local.pipeline_identities[each.value.identity].service_connection_name}: recovers its environment's soft-deleted gateway at lab-up (aiplz-platform/bootstrap, ADR-035)"
}
