output "groups" {
  description = "Persona group object IDs, by display name."
  value       = { for name, g in azuread_group.persona : name => g.object_id }
}

output "gateway_apps" {
  description = "AI gateway app registrations per environment (for gateway-config entra_auth)."
  value = {
    for env, app in azuread_application.gateway : env => {
      client_id                   = app.client_id
      audience                    = "api://${app.client_id}"
      object_id                   = app.object_id
      service_principal_object_id = azuread_service_principal.gateway[env].object_id
    }
  }
}

output "portal_apps" {
  description = "Agent portal app registrations per environment."
  value = {
    for env, app in azuread_application.portal : env => {
      client_id = app.client_id
      scope     = "api://${app.client_id}/access_as_user"
    }
  }
}
