# Workload identity federation: each identity trusts the tokens Azure DevOps issues for its one service
# connection. Issuer and subject come from the service connection (new connections use the Entra issuer
# https://login.microsoftonline.com/<tenant>/v2.0, research/facts.md §9), never hard-coded. The subject names the
# connection's project (sc://<org>/<project>/<connection>), so an agent team's identities trust only connections in
# the team's own project (ADR-047).

resource "azurerm_federated_identity_credential" "ado" {
  for_each = local.pipeline_identities

  name                      = "ado-${each.value.service_connection_name}"
  user_assigned_identity_id = azurerm_user_assigned_identity.pipeline[each.key].id
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = azuredevops_serviceendpoint_azurerm.pipeline[each.key].workload_identity_federation_issuer
  subject                   = azuredevops_serviceendpoint_azurerm.pipeline[each.key].workload_identity_federation_subject
}
