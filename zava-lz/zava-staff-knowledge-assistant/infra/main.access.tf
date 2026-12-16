# Data-plane rights the release pipeline and the agent need beyond the template's grants (ska ADR-0101).
#
# The release jobs (knowledge, agent, evaluation) run as the landing zone's vended **apply** identity
# id-ska-apply-<env>-eus2-001 (ska ADR-0111, ADR-0112). Contributor on the subscription gives it no data
# actions, so this root grants exactly what the scripts call. It is looked up by its vended name, not taken
# from the signed-in identity: plans run as the plan identity, so the client config would name the wrong
# principal in a saved plan. Vending's RBAC Administrator condition allows these roles (none is Owner, UAA or
# RBAC Administrator).

module "naming_apply_identity" {
  source = "../../zava-platform/modules/naming"

  workload    = "${local.workload}-apply"
  environment = var.environment
  location    = var.location
}

module "naming_state" {
  source = "../../zava-platform/modules/naming"

  workload    = "tfstate-${local.workload}"
  environment = var.environment
  location    = var.location
}

# id-ska-apply-<env>-eus2-001 in rg-tfstate-ska-<env>-eus2-001 (vending modules/landing-zone, main.rbac.tf).
data "azurerm_user_assigned_identity" "apply" {
  name                = module.naming_apply_identity.names.user_assigned_identity
  resource_group_name = module.naming_state.names.resource_group
}

# The Foundry account's system-assigned identity: Microsoft Learn documents the keyless Azure AI Search tool
# connection as using it (the template grants the project identity, which the Agent Service standard setup
# uses). Read only after the template has created the account. The template does not output this principal
# yet (hand-over: template fix).
data "azapi_resource" "foundry_account" {
  type        = "Microsoft.CognitiveServices/accounts@2026-05-01"
  resource_id = module.agent_landing_zone.foundry.account_id

  response_export_values = { principal_id = "identity.principalId" }

  depends_on = [module.agent_landing_zone]
}

locals {
  apply_principal_id   = data.azurerm_user_assigned_identity.apply.principal_id
  account_principal_id = data.azapi_resource.foundry_account.output.principal_id

  search_id  = module.agent_landing_zone.search.id
  project_id = module.agent_landing_zone.foundry.projects[local.project_key].id

  data_plane_role_assignments = {
    # knowledge/deploy.py uploads the synthetic corpus.
    release-documents-writer = {
      scope        = module.agent_landing_zone.storage.documents_id
      role         = "Storage Blob Data Contributor"
      principal_id = local.apply_principal_id
    }
    # knowledge/deploy.py creates or updates the index, data source, skillset and indexer and runs it.
    release-search-service = {
      scope        = local.search_id
      role         = "Search Service Contributor"
      principal_id = local.apply_principal_id
    }
    # knowledge smoke query and evaluation retrieval checks.
    release-search-reader = {
      scope        = local.search_id
      role         = "Search Index Data Reader"
      principal_id = local.apply_principal_id
    }
    # agent/deploy.py creates agent versions; evaluation/run.py invokes the agent.
    release-foundry-user = {
      scope        = local.project_id
      role         = "Azure AI User"
      principal_id = local.apply_principal_id
    }
    # Azure AI Search tool (keyless connection) — read-only on the knowledge indexes.
    foundry-account-search-reader = {
      scope        = local.search_id
      role         = "Search Index Data Reader"
      principal_id = local.account_principal_id
    }
  }
}

resource "azurerm_role_assignment" "data_plane" {
  for_each = local.data_plane_role_assignments

  scope                            = each.value.scope
  role_definition_name             = each.value.role
  principal_id                     = each.value.principal_id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
}
