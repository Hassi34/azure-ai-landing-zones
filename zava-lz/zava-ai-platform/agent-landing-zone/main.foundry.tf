# Foundry account + projects with Agent Service standard setup (ai-platform ADR-0018, ADR-0020, ADR-0153):
# BYO Cosmos DB (threads), Storage (files) and AI Search (vector stores), network injection into the agent
# subnet, one capability host per project. No model deployments — models come through the AI gateway
# (ai-platform ADR-0002, ADR-0029). Raw AzAPI at the GA API 2026-05-01, as in Microsoft's reference.

locals {
  foundry_api = "2026-05-01"

  # The Cognitive Services RP rejects concurrent writes below one account (409); children share a lock.
  foundry_lock  = ["${local.resource_group_id}/providers/Microsoft.CognitiveServices/accounts/${local.names.foundry_account}"]
  foundry_retry = { error_message_regex = ["RequestConflict", "Another operation is (in progress|being performed)"] }
}

resource "azapi_resource" "foundry_account" {
  type      = "Microsoft.CognitiveServices/accounts@${local.foundry_api}"
  name      = local.names.foundry_account
  parent_id = local.resource_group_id
  location  = var.location
  tags      = local.tags

  identity {
    type = "SystemAssigned"
  }

  body = {
    kind = "AIServices"
    sku  = { name = "S0" }
    properties = {
      customSubDomainName    = local.names.foundry_account
      allowProjectManagement = true
      disableLocalAuth       = true
      publicNetworkAccess    = "Disabled"
      networkAcls = {
        defaultAction       = "Deny"
        bypass              = "AzureServices"
        ipRules             = []
        virtualNetworkRules = []
      }
      # Agent Service network injection: agents' tool calls leave from the delegated agent subnet.
      networkInjections = [{
        scenario                   = "agent"
        subnetArmId                = local.subnet_ids["agent"]
        useMicrosoftManagedNetwork = false
      }]
    }
  }

  response_export_values = ["properties.endpoint"]

  # Destroyed after the purge action below is created, so on destroy the account goes first and the purge runs after.
  depends_on = [azapi_resource_action.foundry_purge_on_destroy]
}

# Lab lifecycle (platform ADR-0122): a deleted Foundry account stays soft-deleted for 48 hours and blocks a
# rebuild with the same name, so the template purges it right after destroy. Off for production, where the
# soft-delete window is a recovery path. ai-platform ADR-0162.
resource "azapi_resource_action" "foundry_purge_on_destroy" {
  count = var.purge_soft_deleted_on_destroy ? 1 : 0

  type        = "Microsoft.CognitiveServices/locations/resourceGroups/deletedAccounts@2024-10-01"
  resource_id = "/subscriptions/${split("/", local.resource_group_id)[2]}/providers/Microsoft.CognitiveServices/locations/${var.location}/resourceGroups/${split("/", local.resource_group_id)[4]}/deletedAccounts/${local.names.foundry_account}"
  method      = "DELETE"
  when        = "destroy"
}

resource "azapi_resource" "foundry_project" {
  for_each = var.foundry_projects

  type      = "Microsoft.CognitiveServices/accounts/projects@${local.foundry_api}"
  name      = local.project_names[each.key]
  parent_id = azapi_resource.foundry_account.id
  location  = var.location
  tags      = local.tags
  locks     = local.foundry_lock
  retry     = local.foundry_retry

  identity {
    type = "SystemAssigned"
  }

  body = {
    properties = {
      displayName = coalesce(each.value.display_name, local.project_names[each.key])
      description = coalesce(each.value.description, "Agent project ${each.key} of the ${var.workload} landing zone (${var.environment}).")
    }
  }

  response_export_values = ["properties.internalId"]

  depends_on = [azurerm_private_endpoint.foundry]
}

locals {
  project_principal_ids = { for k, p in azapi_resource.foundry_project : k => p.identity[0].principal_id }

  # Workspace GUID of each project; the Agent Service names its blob containers after it.
  project_workspace_ids = {
    for k, p in azapi_resource.foundry_project : k => format("%s-%s-%s-%s-%s",
      substr(p.output.properties.internalId, 0, 8),
      substr(p.output.properties.internalId, 8, 4),
      substr(p.output.properties.internalId, 12, 4),
      substr(p.output.properties.internalId, 16, 4),
      substr(p.output.properties.internalId, 20, 12),
    )
  }

  # Connection names are the resource names (3-33 characters by construction).
  agent_connection_names = {
    cosmos  = local.names.cosmos
    storage = local.names.agent_storage
    search  = local.names.search
  }
}

# --- Agent Service connections (Entra auth) --------------------------------------------------------------

resource "azapi_resource" "connection_cosmos" {
  for_each = var.foundry_projects

  type      = "Microsoft.CognitiveServices/accounts/projects/connections@${local.foundry_api}"
  name      = local.agent_connection_names.cosmos
  parent_id = azapi_resource.foundry_project[each.key].id
  locks     = local.foundry_lock
  retry     = local.foundry_retry

  body = {
    properties = {
      category = "CosmosDB"
      target   = "https://${local.names.cosmos}.documents.azure.com:443/"
      authType = "AAD"
      metadata = {
        ApiType    = "Azure"
        ResourceId = module.cosmos.resource_id
        location   = var.location
      }
    }
  }
}

resource "azapi_resource" "connection_storage" {
  for_each = var.foundry_projects

  type      = "Microsoft.CognitiveServices/accounts/projects/connections@${local.foundry_api}"
  name      = local.agent_connection_names.storage
  parent_id = azapi_resource.foundry_project[each.key].id
  locks     = local.foundry_lock
  retry     = local.foundry_retry

  body = {
    properties = {
      category = "AzureStorageAccount"
      target   = "https://${local.names.agent_storage}.blob.core.windows.net/"
      authType = "AAD"
      metadata = {
        ApiType    = "Azure"
        ResourceId = module.agent_storage.resource_id
        location   = var.location
      }
    }
  }

  depends_on = [azapi_resource.connection_cosmos]
}

resource "azapi_resource" "connection_search" {
  for_each = var.foundry_projects

  type      = "Microsoft.CognitiveServices/accounts/projects/connections@${local.foundry_api}"
  name      = local.agent_connection_names.search
  parent_id = azapi_resource.foundry_project[each.key].id
  locks     = local.foundry_lock
  retry     = local.foundry_retry

  body = {
    properties = {
      category = "CognitiveSearch"
      target   = "https://${local.names.search}.search.windows.net/"
      authType = "AAD"
      metadata = {
        ApiType    = "Azure"
        ResourceId = module.search.resource_id
        location   = var.location
      }
    }
  }

  depends_on = [azapi_resource.connection_storage]
}

# Role assignments need time to apply before the Agent Service validates its stores.
resource "time_sleep" "agent_rbac" {
  create_duration = var.rbac_propagation_wait

  triggers = {
    assignments = join(",", sort([for k, v in azurerm_role_assignment.this : k]))
  }
}

resource "azapi_resource" "capability_host" {
  for_each = var.foundry_projects

  type      = "Microsoft.CognitiveServices/accounts/projects/capabilityHosts@${local.foundry_api}"
  name      = local.names.capability_host
  parent_id = azapi_resource.foundry_project[each.key].id
  locks     = local.foundry_lock
  retry     = local.foundry_retry

  # Project capability hosts take connection lists only; the account capability host is created by the
  # service when the account has an agent network injection.
  body = {
    properties = {
      threadStorageConnections = [azapi_resource.connection_cosmos[each.key].name]
      storageConnections       = [azapi_resource.connection_storage[each.key].name]
      vectorStoreConnections   = [azapi_resource.connection_search[each.key].name]
    }
  }

  depends_on = [
    time_sleep.agent_rbac,
    azapi_resource.connection_search,
    module.cosmos,
    module.agent_storage,
    module.search,
    azurerm_private_endpoint.foundry,
  ]
}

# --- Application Insights connection (Foundry tracing, ai-platform ADR-0158) -------------------------------

resource "azapi_resource" "connection_application_insights" {
  type      = "Microsoft.CognitiveServices/accounts/connections@${local.foundry_api}"
  name      = local.names.application_insights
  parent_id = azapi_resource.foundry_account.id
  locks     = local.foundry_lock
  retry     = local.foundry_retry

  body = {
    properties = {
      category      = "AppInsights"
      target        = module.application_insights.resource_id
      authType      = "ApiKey"
      isSharedToAll = true
      metadata = {
        ApiType    = "Azure"
        ResourceId = module.application_insights.resource_id
      }
    }
  }

  # The connection string is not a key (local auth is off on Application Insights; senders use Entra),
  # but it is still kept out of state.
  sensitive_body = {
    properties = {
      credentials = { key = module.application_insights.connection_string }
    }
  }
  sensitive_body_version = {
    "properties.credentials.key" = "1"
  }

  depends_on = [azapi_resource.capability_host]
}
