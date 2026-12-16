# Role assignments made by the template (ai-platform ADR-0159). The Entra app role assignments on the
# gateway app registration (project identities → Model.Invoke, Search → its embeddings contract) are made by
# zava-platform/identity/assignments (platform ADR-0112); this module outputs the principal IDs.

locals {
  # Foundry project managed identity: Agent Service standard setup + runtime access to the landing zone.
  project_role_specs = {
    cosmos_operator      = { scope = module.cosmos.resource_id, role = "Cosmos DB Operator" }
    agent_storage        = { scope = module.agent_storage.resource_id, role = "Storage Blob Data Contributor" }
    search_index         = { scope = module.search.resource_id, role = "Search Index Data Contributor" }
    search_service       = { scope = module.search.resource_id, role = "Search Service Contributor" }
    documents_reader     = { scope = module.documents_storage.resource_id, role = "Storage Blob Data Reader" }
    acr_pull             = { scope = module.container_registry.resource_id, role = "AcrPull" }
    app_config_reader    = { scope = module.app_configuration.resource_id, role = "App Configuration Data Reader" }
    key_vault_secrets    = { scope = module.key_vault.resource_id, role = "Key Vault Secrets User" }
    telemetry_publishing = { scope = module.application_insights.resource_id, role = "Monitoring Metrics Publisher" }
  }

  # Workload identity of Container Apps apps and Durable Task workers.
  workload_role_specs = merge(
    {
      acr_pull             = { scope = module.container_registry.resource_id, role = "AcrPull" }
      app_config_reader    = { scope = module.app_configuration.resource_id, role = "App Configuration Data Reader" }
      key_vault_secrets    = { scope = module.key_vault.resource_id, role = "Key Vault Secrets User" }
      telemetry_publishing = { scope = module.application_insights.resource_id, role = "Monitoring Metrics Publisher" }
    },
    var.enable_durable_task_scheduler ? {
      durable_task = { scope = try(azapi_resource.durable_task_scheduler[0].id, null), role = "Durable Task Data Contributor" }
    } : {},
  )

  role_assignments = merge(
    {
      for pair in setproduct(keys(var.foundry_projects), keys(local.project_role_specs)) :
      "project-${pair[0]}-${pair[1]}" => merge(local.project_role_specs[pair[1]], { principal_id = local.project_principal_ids[pair[0]] })
    },
    {
      # AI Search indexers read the knowledge documents with their managed identity.
      search-documents-reader = {
        scope        = module.documents_storage.resource_id
        role         = "Storage Blob Data Reader"
        principal_id = local.search_principal_id
      }
    },
    var.enable_container_apps ? {
      for key, spec in local.workload_role_specs : "workload-${key}" => merge(spec, { principal_id = module.workload_identity[0].principal_id })
    } : {},
  )
}

resource "azurerm_role_assignment" "this" {
  for_each = local.role_assignments

  scope                            = each.value.scope
  role_definition_name             = each.value.role
  principal_id                     = each.value.principal_id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
}

# --- Grants that need the capability host first (Microsoft's standard setup order) ------------------------

# Blob Data Owner restricted to the containers the Agent Service creates for this project
# (<workspace-id>*-azureml-agent), without blob tag operations.
resource "azurerm_role_assignment" "agent_storage_containers" {
  for_each = var.foundry_projects

  scope                            = module.agent_storage.resource_id
  role_definition_name             = "Storage Blob Data Owner"
  principal_id                     = local.project_principal_ids[each.key]
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
  condition_version                = "2.0"
  condition                        = <<-CONDITION
    (
      (
        !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/tags/read'})
        AND  !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/filter/action'})
        AND  !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/tags/write'})
      )
      OR
      (@Resource[Microsoft.Storage/storageAccounts/blobServices/containers:name] StringStartsWithIgnoreCase '${local.project_workspace_ids[each.key]}'
      AND @Resource[Microsoft.Storage/storageAccounts/blobServices/containers:name] StringLikeIgnoreCase '*-azureml-agent')
    )
  CONDITION

  depends_on = [azapi_resource.capability_host]
}

# Cosmos DB data-plane role on the database the Agent Service creates (enterprise_memory). Never create
# that database here.
resource "azapi_resource" "cosmos_enterprise_memory" {
  for_each = var.foundry_projects

  type      = "Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15"
  name      = uuidv5("url", "${local.names.cosmos}|${each.key}|enterprise_memory")
  parent_id = module.cosmos.resource_id

  body = {
    properties = {
      principalId      = local.project_principal_ids[each.key]
      roleDefinitionId = "${module.cosmos.resource_id}/sqlRoleDefinitions/00000000-0000-0000-0000-000000000002" # Cosmos DB Built-in Data Contributor
      scope            = "${module.cosmos.resource_id}/dbs/enterprise_memory"
    }
  }

  depends_on = [azapi_resource.capability_host]
}
