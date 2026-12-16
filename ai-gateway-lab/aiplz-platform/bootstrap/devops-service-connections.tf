# Azure Resource Manager service connections with workload identity federation, one per pipeline identity (ADR-022),
# in the project of the identity's repository (ADR-047). Pipelines reference them by name
# (sc-<repo>-<env>-<plan|apply>); Terraform's OIDC settings use their IDs from the variable groups (brief §5.4).

resource "azuredevops_serviceendpoint_azurerm" "pipeline" {
  for_each = local.pipeline_identities

  project_id                             = local.project_ids[each.value.project]
  service_endpoint_name                  = each.value.service_connection_name
  description                            = "${title(each.value.role)} identity ${each.value.identity_name} for ${local.repositories[each.value.repository].name} (${each.value.environment}). Managed by aiplz-platform/bootstrap."
  service_endpoint_authentication_scheme = "WorkloadIdentityFederation"

  credentials {
    serviceprincipalid = azurerm_user_assigned_identity.pipeline[each.key].client_id
  }

  azurerm_spn_tenantid      = var.tenant_id
  azurerm_subscription_id   = var.subscription_id
  azurerm_subscription_name = var.subscription_name

  # No validation call at creation: the federated credential is created from this connection's issuer and subject,
  # so it cannot exist yet.
  features {
    validate = false
  }
}
