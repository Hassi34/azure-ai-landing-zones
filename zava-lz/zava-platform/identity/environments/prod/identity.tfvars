# Committed values for the identity pipeline (platform ADR-0117). Membership changes are reviewed by PR.

tenant_id = "11111111-1111-4111-8111-111111111111"

group_members = {
  "Platform-Owners"       = ["john.doe@contoso.com"]
  "Platform-Contributors" = ["john.doe@contoso.com"]
  "Network-Ops"           = ["john.doe@contoso.com"]
  "Security-Ops"          = ["john.doe@contoso.com"]
  "AI-Platform-Ops"       = ["john.doe@contoso.com"]
  "App-ska-Owners"        = ["john.doe@contoso.com"]
  "App-ska-Devs"          = []
  "FinOps-Readers"        = []
  "Auditors"              = []
  "Agent-Portal-Users"    = ["john.doe@contoso.com"]
}

# Added once the agent portal is deployed (platform ADR-0109):
# portal_redirect_uris      = { dev = ["https://<swa-dev-host>/"], prod = ["https://<swa-prod-host>/"] }
# portal_backend_identities = { dev = { principal_id = "<backend-mi-object-id>" }, prod = { principal_id = "<...>" } }
