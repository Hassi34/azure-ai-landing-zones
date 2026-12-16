locals {
  # RBAC persona groups (platform ADR-0053, ADR-0105).
  personas = {
    "Platform-Owners"       = "Owners of the Zava platform landing zone; approve platform changes."
    "Platform-Contributors" = "Contribute to platform landing zone code and operations."
    "Network-Ops"           = "Operate connectivity: hub, firewall, DNS, spokes."
    "Security-Ops"          = "Operate security: policy, Defender, exemptions; approve PHI access contracts."
    "AI-Platform-Ops"       = "Operate the AI gateway, agent landing zone template and agent portal."
    "App-ska-Owners"        = "Owners of the staff knowledge assistant landing zones."
    "App-ska-Devs"          = "Developers of the staff knowledge assistant."
    "FinOps-Readers"        = "Read cost and budget data."
    "Auditors"              = "Read-only audit access, including AI trace workspaces."
    "Agent-Portal-Users"    = "Users allowed to sign in to the agent portal (assigned individually on Entra ID Free)."
  }

  # AI gateway app roles (ai-platform ADR-0011).
  gateway_roles = {
    "Model.Invoke" = "Call LLM model endpoints through the AI gateway."
    "MCP.Invoke"   = "Call MCP tools published through the AI gateway."
    "Agent.Invoke" = "Call agents (A2A) published through the AI gateway."
  }

  gateway_role_keys = { for p in setproduct(var.environments, keys(local.gateway_roles)) : "${p[0]}/${p[1]}" => { environment = p[0], role = p[1] } }

  member_upns = toset(flatten([for g, upns in var.group_members : [for u in upns : lower(u)]]))

  user_object_ids = length(local.member_upns) == 0 ? {} : {
    for u in data.azuread_users.members[0].users : lower(u.user_principal_name) => u.object_id
  }
}
