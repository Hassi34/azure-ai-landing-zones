# App role assignments (platform ADR-0107, ADR-0112). Apps and groups are looked up by their
# deterministic names from identity/ (platform ADR-0080).

data "azuread_application" "gateway" {
  for_each     = var.environments
  display_name = "app-aigw-${each.key}"
}

data "azuread_service_principal" "gateway" {
  for_each  = var.environments
  client_id = data.azuread_application.gateway[each.key].client_id
}

data "azuread_application" "portal" {
  for_each     = var.environments
  display_name = "app-portal-${each.key}"
}

data "azuread_service_principal" "portal" {
  for_each  = var.environments
  client_id = data.azuread_application.portal[each.key].client_id
}

data "azuread_group" "portal_users" {
  display_name     = "Agent-Portal-Users"
  security_enabled = true
}

locals {
  # Entra ID Free can't assign groups, so every member is assigned individually (platform ADR-0107).
  portal_user_assignments = {
    for p in setproduct(var.environments, data.azuread_group.portal_users.members) :
    "${p[0]}/${p[1]}" => { environment = p[0], principal_object_id = p[1] }
  }

  default_access_role_id = "00000000-0000-0000-0000-000000000000"
}

# Sign-in to the agent portal (assignment required on its service principal).
resource "azuread_app_role_assignment" "portal_users" {
  for_each = local.portal_user_assignments

  app_role_id         = local.default_access_role_id
  principal_object_id = each.value.principal_object_id
  resource_object_id  = data.azuread_service_principal.portal[each.value.environment].object_id
}

# Agent.Invoke on the gateway, so on-behalf-of tokens from the portal carry the role.
resource "azuread_app_role_assignment" "portal_users_agent_invoke" {
  for_each = local.portal_user_assignments

  app_role_id         = data.azuread_service_principal.gateway[each.value.environment].app_role_ids["Agent.Invoke"]
  principal_object_id = each.value.principal_object_id
  resource_object_id  = data.azuread_service_principal.gateway[each.value.environment].object_id
}

# Agents and other workload identities calling the gateway.
resource "azuread_app_role_assignment" "gateway" {
  for_each = var.gateway_role_assignments

  app_role_id         = data.azuread_service_principal.gateway[each.value.environment].app_role_ids[each.value.role]
  principal_object_id = each.value.principal_object_id
  resource_object_id  = data.azuread_service_principal.gateway[each.value.environment].object_id
}

# Microsoft Graph application permissions for workload pipeline identities (platform ADR-0121). Granting
# Graph app roles needs Privileged Role Administrator, which is why they live in this admin-run root.
data "azuread_application_published_app_ids" "well_known" {}

data "azuread_service_principal" "msgraph" {
  client_id = data.azuread_application_published_app_ids.well_known.result["MicrosoftGraph"]
}

data "azuread_service_principal" "graph_application_reader" {
  for_each     = var.graph_application_readers
  display_name = each.key
}

resource "azuread_app_role_assignment" "graph_application_read" {
  for_each = var.graph_application_readers

  app_role_id         = data.azuread_service_principal.msgraph.app_role_ids["Application.Read.All"]
  principal_object_id = data.azuread_service_principal.graph_application_reader[each.key].object_id
  resource_object_id  = data.azuread_service_principal.msgraph.object_id
}

# Admin consent for the agent portal SPA (zava-agent-portal hand-over §3): its own access_as_user scope and
# the sign-in basics, so users are never asked to consent. Needs DelegatedPermissionGrant.ReadWrite.All through the
# administrator who runs this root.
resource "azuread_service_principal_delegated_permission_grant" "portal_self" {
  for_each = var.portal_admin_consent ? var.environments : toset([])

  service_principal_object_id          = data.azuread_service_principal.portal[each.key].object_id
  resource_service_principal_object_id = data.azuread_service_principal.portal[each.key].object_id
  claim_values                         = ["access_as_user"]
}

resource "azuread_service_principal_delegated_permission_grant" "portal_graph" {
  for_each = var.portal_admin_consent ? var.environments : toset([])

  service_principal_object_id          = data.azuread_service_principal.portal[each.key].object_id
  resource_service_principal_object_id = data.azuread_service_principal.msgraph.object_id
  claim_values                         = ["openid", "profile", "offline_access", "User.Read"]
}

output "assignment_count" {
  description = "Number of app role assignments managed here."
  value = {
    portal_users      = length(azuread_app_role_assignment.portal_users)
    gateway_for_users = length(azuread_app_role_assignment.portal_users_agent_invoke)
    gateway_for_apps  = length(azuread_app_role_assignment.gateway)
    graph_app_read    = length(azuread_app_role_assignment.graph_application_read)
    portal_consent    = length(azuread_service_principal_delegated_permission_grant.portal_self) + length(azuread_service_principal_delegated_permission_grant.portal_graph)
  }
}
