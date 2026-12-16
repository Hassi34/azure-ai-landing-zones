# =============================================================================
# usage-pipeline: the optional per-request usage ledger (ADR-051), AI Citadel's usage pipeline with the central Log
# Analytics workspace as the store. The gateway's logger (stacks/gateway) sends one usage event per request to the
# event hub; the usage ledger function (functions/usage-ledger) reads them and writes AiplzUsage_CL through the Logs
# Ingestion API. Counts and metadata only: the gateway never puts message text or personal data values in an event,
# and the function keeps only the schema's columns (functions/usage-ledger/usage_schema.json).
#
# Microsoft Learn (checked 2026-12-07):
#   - Event Hubs Standard: private endpoints (not Basic), 20 consumer groups, 7-day retention
#     (event-hubs/compare-tiers, private-link-service); local auth off with disableLocalAuth
#     (authenticate-shared-access-signature); zone privatelink.servicebus.windows.net, group namespace
#     (private-link/private-endpoint-dns).
#   - Consumer: a Flex Consumption function (VNet integration through a Microsoft.App/environments subnet, identity
#     connections <PREFIX>__fullyQualifiedNamespace and __credential, functions-networking-options, manage-connections)
#     writing through the Logs Ingestion API (logs-ingestion-api-overview: the caller needs Monitoring Metrics
#     Publisher on the DCR). Not Azure Monitor's own Event Hubs ingestion (logs/ingest-logs-event-hub): it is in
#     preview, needs a workspace on a commitment tier (100 GB a day) or a dedicated cluster, and reaches a namespace
#     without public access only through the trusted-services exception, whose list does not name it (ADR-051).
# =============================================================================

locals {
  schema  = jsondecode(file("${path.module}/../../functions/usage-ledger/usage_schema.json"))
  columns = [for c in local.schema.columns : { name = c.name, type = c.type, description = c.description }]
  # The workspace's table API spells the date type dateTime; DCR stream declarations spell it datetime.
  table_types = { datetime = "dateTime" }
  # The function's connection setting prefix: <prefix>__fullyQualifiedNamespace and friends (identity-based).
  event_hub_connection = "UsageEventHub"
  namespace_host       = "${var.names.event_hubs_namespace}.servicebus.windows.net"
}

# ---------------------------------------------------------------------------------------------- Event Hubs
# tflint-ignore: azurerm_resources_missing_prevent_destroy # optional pipeline (ADR-051): usage_pipeline_enabled = false must remove it; it holds only transient events or the function package, the ledger lives in Log Analytics
resource "azurerm_eventhub_namespace" "this" {
  name                          = var.names.event_hubs_namespace
  location                      = var.location
  resource_group_name           = var.resource_group_name
  sku                           = "Standard" # Basic has no private endpoint and one consumer group
  capacity                      = 1
  auto_inflate_enabled          = false
  local_authentication_enabled  = false # Entra only: APIM and the function use managed identities
  public_network_access_enabled = false # the private endpoint only (no trusted-services exception either)
  minimum_tls_version           = "1.2"
  tags                          = var.tags
}

# tflint-ignore: azurerm_resources_missing_prevent_destroy # optional pipeline (ADR-051): usage_pipeline_enabled = false must remove it; it holds only transient events or the function package, the ledger lives in Log Analytics
resource "azurerm_eventhub" "usage" {
  name              = var.names.event_hub
  namespace_id      = azurerm_eventhub_namespace.this.id
  partition_count   = var.partition_count
  message_retention = var.event_retention_days # events wait here while the function is down
}

# The function's own reader position (checkpoints in its storage account), apart from $Default.
resource "azurerm_eventhub_consumer_group" "ledger" {
  name                = var.names.consumer_group
  namespace_name      = azurerm_eventhub_namespace.this.name
  eventhub_name       = azurerm_eventhub.usage.name
  resource_group_name = var.resource_group_name
}

resource "azurerm_private_endpoint" "event_hubs" {
  name                          = var.names.private_endpoint
  location                      = var.location
  resource_group_name           = var.resource_group_name
  subnet_id                     = var.private_endpoint.subnet_id
  custom_network_interface_name = "${var.names.private_endpoint}-nic"
  tags                          = var.tags

  private_service_connection {
    name                           = "psc-${var.names.event_hubs_namespace}"
    private_connection_resource_id = azurerm_eventhub_namespace.this.id
    subresource_names              = ["namespace"]
    is_manual_connection           = false
  }

  private_dns_zone_group {
    name                 = "evhns-dns-group"
    private_dns_zone_ids = [var.private_endpoint.private_dns_zone_id]
  }
}

# nsg-pe rules 130 and 140 admit snet-apim-out and snet-func only (modules/network-hub).
resource "azurerm_private_endpoint_application_security_group_association" "event_hubs" {
  private_endpoint_id           = azurerm_private_endpoint.event_hubs.id
  application_security_group_id = var.private_endpoint.application_security_group_id
}

# ---------------------------------------------------------------------------------------------- the store
# AiplzUsage_CL in the central workspace, its columns from the schema file. Interactive retention for the whole
# period, so a year of charging can be queried directly.
resource "azurerm_log_analytics_workspace_table_custom_log" "usage" {
  name                    = var.names.table
  workspace_id            = var.log_analytics_workspace_id
  description             = "Per-request usage ledger of the AI gateway (ADR-051): counts and metadata, never message text."
  plan                    = "Analytics"
  retention_in_days       = var.table_retention_days
  total_retention_in_days = var.table_retention_days

  dynamic "column" {
    for_each = local.columns
    content {
      name        = column.value.name
      type        = lookup(local.table_types, column.value.type, column.value.type)
      description = column.value.description
    }
  }
}

# Public ingestion endpoint: lab compromise "Telemetry" (ADR-013, no Azure Monitor Private Link Scope), as for App
# Insights. A DCE also keeps the door open for AMPLS, which needs one (logs-ingestion-api-overview).
resource "azurerm_monitor_data_collection_endpoint" "usage" {
  name                          = var.names.data_collection_endpoint
  location                      = var.location
  resource_group_name           = var.resource_group_name
  public_network_access_enabled = true
  description                   = "Logs Ingestion API endpoint of the usage ledger function (ADR-051)."
  tags                          = var.tags
}

# The stream declares exactly the schema's columns: the Logs Ingestion API drops anything else the function sent.
resource "azurerm_monitor_data_collection_rule" "usage" {
  name                        = var.names.data_collection_rule
  location                    = var.location
  resource_group_name         = var.resource_group_name
  data_collection_endpoint_id = azurerm_monitor_data_collection_endpoint.usage.id
  description                 = "Usage events (ledger function) into ${var.names.table} (ADR-051)."
  tags                        = var.tags

  stream_declaration {
    stream_name = var.names.stream

    dynamic "column" {
      for_each = local.columns
      content {
        name = column.value.name
        type = column.value.type
      }
    }
  }

  destinations {
    log_analytics {
      name                  = "central"
      workspace_resource_id = var.log_analytics_workspace_id
    }
  }

  data_flow {
    streams       = [var.names.stream]
    destinations  = ["central"]
    transform_kql = "source"
    output_stream = "Custom-${var.names.table}"
  }

  # The table must exist before a flow can name it.
  depends_on = [azurerm_log_analytics_workspace_table_custom_log.usage]
}

# ---------------------------------------------------------------------------------------------- the consumer
# One user-assigned identity for everything the function does, so its roles exist before the app starts.
resource "azurerm_user_assigned_identity" "ledger" {
  name                = var.names.identity
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = var.tags
}

# Host state, Event Hubs checkpoints and the deployment package. Keyless (shared key off), reachable only from
# snet-func (service endpoint) and trusted Azure services. Terraform manages it through the management plane only.
# tflint-ignore: azurerm_resources_missing_prevent_destroy # optional pipeline (ADR-051): usage_pipeline_enabled = false must remove it; it holds only transient events or the function package, the ledger lives in Log Analytics
resource "azurerm_storage_account" "ledger" {
  #checkov:skip=CKV2_AZURE_1:Lab compromise "Secrets" (ADR-013): Microsoft-managed keys.
  #checkov:skip=CKV2_AZURE_33:snet-func reaches it through the Microsoft.Storage service endpoint; no private endpoint in the lab (ADR-051).
  #checkov:skip=CKV_AZURE_33:Queues are not used: blobs hold the host state, checkpoints and the package.
  #checkov:skip=CKV_AZURE_59:Public endpoint closed by network rules (Deny; snet-func and trusted services only).
  #checkov:skip=CKV_AZURE_206:Locally redundant storage in the lab (cost); the ledger itself is in Log Analytics.
  #checkov:skip=CKV2_AZURE_38:Soft delete adds nothing: the blobs are rebuilt by the host and the next deployment.
  #checkov:skip=CKV2_AZURE_40:Shared key access is off (shared_access_key_enabled = false).
  #checkov:skip=CKV2_AZURE_41:No SAS is ever issued: shared key access is off.
  #checkov:skip=CKV2_AZURE_47:No anonymous blob access (allow_nested_items_to_be_public = false).
  name                            = var.names.storage_account
  location                        = var.location
  resource_group_name             = var.resource_group_name
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  account_kind                    = "StorageV2"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  shared_access_key_enabled       = false
  default_to_oauth_authentication = true
  allow_nested_items_to_be_public = false
  tags                            = var.tags

  network_rules {
    default_action             = "Deny"
    bypass                     = ["AzureServices"]
    virtual_network_subnet_ids = [var.functions_subnet_id]
  }
}

# tflint-ignore: azurerm_resources_missing_prevent_destroy # optional pipeline (ADR-051): usage_pipeline_enabled = false must remove it; it holds only transient events or the function package, the ledger lives in Log Analytics
resource "azurerm_storage_container" "package" {
  #checkov:skip=CKV2_AZURE_21:Blob logging is not needed for a deployment package container (ADR-051).
  name                  = var.names.deployment_container
  storage_account_id    = azurerm_storage_account.ledger.id
  container_access_type = "private"
}

resource "azurerm_service_plan" "ledger" {
  #checkov:skip=CKV_AZURE_225:Flex Consumption (FC1) scales per execution; zone redundancy is a production choice (ADR-051).
  #checkov:skip=CKV_AZURE_212:Flex Consumption has no fixed instance count; events wait in the event hub for 7 days (ADR-051).
  name                = var.names.service_plan
  location            = var.location
  resource_group_name = var.resource_group_name
  os_type             = "Linux"
  sku_name            = "FC1" # Flex Consumption: pay per execution, scales to zero
  tags                = var.tags
}

# The usage ledger function: Event Hubs trigger -> Logs Ingestion API. Its code is deployed by the platform CD
# (scripts/deploy_usage_ledger.py) after this stack, never by Terraform.
# Lab compromise: the site keeps public network access for the Microsoft-hosted CD agent's deployment (SCM, Entra
# sign-in only: basic publishing credentials are off). The site itself admits nobody (ip_restriction_default_action
# Deny) and has no HTTP function; the trigger pulls from the event hub through snet-func.
# verify on the first deployment: the zip deployment writes the package to a storage account that admits snet-func
# and trusted services only; Flex Consumption runs Python 3.12 in East US 2 (az functionapp list-flexconsumption-locations).
resource "azurerm_function_app_flex_consumption" "ledger" {
  name                                           = var.names.function_app
  location                                       = var.location
  resource_group_name                            = var.resource_group_name
  service_plan_id                                = azurerm_service_plan.ledger.id
  runtime_name                                   = "python"
  runtime_version                                = "3.12"
  storage_container_type                         = "blobContainer"
  storage_container_endpoint                     = "${azurerm_storage_account.ledger.primary_blob_endpoint}${azurerm_storage_container.package.name}"
  storage_authentication_type                    = "UserAssignedIdentity"
  storage_user_assigned_identity_id              = azurerm_user_assigned_identity.ledger.id
  virtual_network_subnet_id                      = var.functions_subnet_id
  https_only                                     = true
  public_network_access_enabled                  = true
  webdeploy_publish_basic_authentication_enabled = false
  tags                                           = var.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.ledger.id]
  }

  site_config {
    ip_restriction_default_action          = "Deny"
    scm_ip_restriction_default_action      = "Allow"
    minimum_tls_version                    = "1.2"
    application_insights_connection_string = var.application_insights.connection_string
  }

  app_settings = {
    # Host storage and the trigger, identity-based (manage-connections).
    "AzureWebJobsStorage__accountName"                       = azurerm_storage_account.ledger.name
    "AzureWebJobsStorage__credential"                        = "managedidentity"
    "AzureWebJobsStorage__clientId"                          = azurerm_user_assigned_identity.ledger.client_id
    "${local.event_hub_connection}__fullyQualifiedNamespace" = local.namespace_host
    "${local.event_hub_connection}__credential"              = "managedidentity"
    "${local.event_hub_connection}__clientId"                = azurerm_user_assigned_identity.ledger.client_id
    "USAGE_EVENT_HUB"                                        = azurerm_eventhub.usage.name
    "USAGE_CONSUMER_GROUP"                                   = azurerm_eventhub_consumer_group.ledger.name
    "USAGE_LOGS_INGESTION_ENDPOINT"                          = azurerm_monitor_data_collection_endpoint.usage.logs_ingestion_endpoint
    "USAGE_DCR_IMMUTABLE_ID"                                 = azurerm_monitor_data_collection_rule.usage.immutable_id
    "USAGE_STREAM"                                           = var.names.stream
    "AZURE_CLIENT_ID"                                        = azurerm_user_assigned_identity.ledger.client_id
    # App Insights has local authentication off: the function's own telemetry is sent with its identity.
    "APPLICATIONINSIGHTS_AUTHENTICATION_STRING" = "ClientId=${azurerm_user_assigned_identity.ledger.client_id};Authorization=AAD"
  }

  # The function reads, writes its state and ingests only once its roles exist.
  depends_on = [azurerm_role_assignment.ledger]

  lifecycle {
    # Written by scripts/deploy_usage_ledger.py after each deployment: the package it deployed (ADR-033 style, deploy only
    # when it changed).
    ignore_changes = [tags["usage-ledger-package"]]
  }
}

locals {
  ledger_role_assignments = {
    event_hubs_receiver = { scope = azurerm_eventhub.usage.id, role = "Azure Event Hubs Data Receiver", why = "reads the usage events (trigger)" }
    storage_owner       = { scope = azurerm_storage_account.ledger.id, role = "Storage Blob Data Owner", why = "keeps the host state and checkpoints and reads its package" }
    dcr_publisher       = { scope = azurerm_monitor_data_collection_rule.usage.id, role = "Monitoring Metrics Publisher", why = "writes AiplzUsage_CL through the Logs Ingestion API" }
    appi_publisher      = { scope = var.application_insights.id, role = "Monitoring Metrics Publisher", why = "sends its own telemetry with Entra ID (App Insights local auth is off)" }
  }
}

resource "azurerm_role_assignment" "ledger" {
  for_each = local.ledger_role_assignments

  scope                = each.value.scope
  role_definition_name = each.value.role
  principal_id         = azurerm_user_assigned_identity.ledger.principal_id
  principal_type       = "ServicePrincipal"
  description          = "${var.names.function_app} ${each.value.why} (ADR-051)."
}
