# Plan and apply managed identities per layer and environment (platform ADR-0013, ADR-0093). Each lives
# in its layer's state resource group (platform ADR-0092).
module "identity" {
  source   = "Azure/avm-res-managedidentity-userassignedidentity/azurerm"
  version  = "0.6.0"
  for_each = local.identities

  name                = module.naming_identity[each.key].names.user_assigned_identity
  location            = var.location
  resource_group_name = azurerm_resource_group.state[each.value.layer].name

  tags             = module.tags_state.tags
  enable_telemetry = var.enable_telemetry
}

# Federated credential: trusts tokens Azure DevOps issues for the matching service connection.
resource "azurerm_federated_identity_credential" "azure_devops" {
  for_each = local.identities

  name                      = "ado-${azuredevops_serviceendpoint_azurerm.layer[each.key].service_endpoint_name}"
  user_assigned_identity_id = module.identity[each.key].resource_id
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = azuredevops_serviceendpoint_azurerm.layer[each.key].workload_identity_federation_issuer
  subject                   = azuredevops_serviceendpoint_azurerm.layer[each.key].workload_identity_federation_subject
}
