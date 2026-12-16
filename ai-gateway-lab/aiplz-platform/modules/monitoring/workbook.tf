# =============================================================================
# Showback workbook for FinOps (guide page 10, ADR-017): token metrics per app, model and environment from
# llm-emit-token-metric (customMetrics), and throttled calls from the gateway's requests. Prices are not stored here.
# With the optional usage pipeline (ADR-051) a second tab, "Per-request usage", reads the ledger table AiplzUsage_CL
# in the workspace: one row per call, kept 365 days. The tab exists only while the pipeline is on.
# =============================================================================

locals {
  workbook_queries = [
    {
      title         = "Tokens per app per day (last 30 days)"
      visualization = "barchart"
      query         = <<-KQL
        customMetrics
        | where timestamp > ago(30d) and name == "Total Tokens"
        | extend app = tostring(customDimensions.app)
        | summarize tokens = sum(valueSum) by day = bin(timestamp, 1d), app
        | order by day asc
      KQL
    },
    {
      title         = "Tokens by app, model and environment (last 30 days)"
      visualization = "table"
      query         = <<-KQL
        customMetrics
        | where timestamp > ago(30d) and name in ("Prompt Tokens", "Completion Tokens", "Total Tokens")
        | extend app = tostring(customDimensions.app), model = tostring(customDimensions.model), env = tostring(customDimensions.env)
        | summarize tokens = sum(valueSum) by app, model, env, name
        | order by app asc, model asc
      KQL
    },
    {
      title         = "Throttled calls (429) per day"
      visualization = "barchart"
      query         = <<-KQL
        requests
        | where timestamp > ago(30d) and resultCode == "429"
        | summarize throttled = count() by day = bin(timestamp, 1d), operation_Name
        | order by day asc
      KQL
    },
  ]

  # The ledger (ADR-051): counts and metadata per request, never message text.
  ledger_queries = var.usage_ledger_table == null ? [] : [
    {
      title         = "Tokens per app and model per day (last 30 days)"
      visualization = "barchart"
      query         = <<-KQL
        ${var.usage_ledger_table}
        | where TimeGenerated > ago(30d) and Outcome == "response"
        | summarize tokens = sum(TotalTokens) by day = bin(TimeGenerated, 1d), App, Model
        | order by day asc
      KQL
    },
    {
      title         = "Tokens and calls per app per month (for charging)"
      visualization = "table"
      query         = <<-KQL
        ${var.usage_ledger_table}
        | where TimeGenerated > ago(365d)
        | summarize calls = count(), prompt_tokens = sum(PromptTokens), completion_tokens = sum(ResponseTokens), total_tokens = sum(TotalTokens) by month = startofmonth(TimeGenerated), App, Model, Environment
        | order by month desc, App asc
      KQL
    },
    {
      title         = "Refusals and errors by code (last 30 days)"
      visualization = "table"
      query         = <<-KQL
        ${var.usage_ledger_table}
        | where TimeGenerated > ago(30d) and Outcome != "response"
        | summarize calls = count() by Outcome, ErrorCode, StatusCode, App
        | order by calls desc
      KQL
    },
    {
      title         = "Top callers (last 30 days)"
      visualization = "table"
      query         = <<-KQL
        ${var.usage_ledger_table}
        | where TimeGenerated > ago(30d)
        | summarize calls = count(), tokens = sum(TotalTokens), refused = countif(Outcome == "refused"), pii_entities = sum(PiiEntityCount) by App, CallerKind, Entrance, DataClassification
        | top 10 by tokens desc
      KQL
    },
  ]

  intro = {
    type = 1
    name = "intro"
    content = {
      json = "## AI gateway showback\nToken usage per app, model and environment from the gateway's `llm-emit-token-metric` policy. Usage only: no prompt or completion is logged."
    }
  }
  metric_items = [for i, q in local.workbook_queries : {
    type = 3
    name = "query-${i}"
    content = {
      version       = "KqlItem/1.0"
      query         = q.query
      size          = 0
      title         = q.title
      queryType     = 0
      resourceType  = "microsoft.insights/components"
      visualization = q.visualization
    }
  }]
  ledger_items = [for i, q in local.ledger_queries : {
    type = 3
    name = "ledger-query-${i}"
    content = {
      version                 = "KqlItem/1.0"
      query                   = q.query
      size                    = 0
      title                   = q.title
      queryType               = 0
      resourceType            = "microsoft.operationalinsights/workspaces"
      crossComponentResources = [azurerm_log_analytics_workspace.this.id]
      visualization           = q.visualization
    }
  }]

  # Two tabs only with the ledger; otherwise the token metrics alone.
  ledger_workbook_items = [
    local.intro,
    {
      type = 11
      name = "tabs"
      content = {
        version = "LinkItem/1.0"
        style   = "tabs"
        links = [
          { id = "metrics", cellValue = "tab", linkTarget = "parameter", linkLabel = "Token metrics", subTarget = "metrics", style = "link" },
          { id = "ledger", cellValue = "tab", linkTarget = "parameter", linkLabel = "Per-request usage", subTarget = "ledger", style = "link" },
        ]
      }
    },
    {
      type                  = 12
      name                  = "group-metrics"
      content               = { version = "NotebookGroup/1.0", groupType = "editable", items = local.metric_items }
      conditionalVisibility = { parameterName = "tab", comparison = "isEqualTo", value = "metrics" }
    },
    {
      type = 12
      name = "group-ledger"
      content = {
        version   = "NotebookGroup/1.0"
        groupType = "editable"
        items = concat([{
          type = 1
          name = "ledger-intro"
          content = {
            json = "### Per-request usage\nOne row per gateway call in `${coalesce(var.usage_ledger_table, "-")}` (usage pipeline, ADR-051): app, model, tokens, outcome and error code. Counts and metadata only: no message text, no personal data values."
          }
        }], local.ledger_items)
      }
      conditionalVisibility = { parameterName = "tab", comparison = "isEqualTo", value = "ledger" }
    },
  ]

  # The two layouts differ in shape, so the choice is made on their JSON.
  workbook_json = var.usage_ledger_table == null ? jsonencode({
    version             = "Notebook/1.0"
    items               = concat([local.intro], local.metric_items)
    fallbackResourceIds = [azurerm_application_insights.this.id]
    "$schema"           = "https://github.com/Microsoft/Application-Insights-Workbooks/blob/master/schema/workbook.json"
    }) : jsonencode({
    version             = "Notebook/1.0"
    items               = local.ledger_workbook_items
    fallbackResourceIds = [azurerm_application_insights.this.id]
    "$schema"           = "https://github.com/Microsoft/Application-Insights-Workbooks/blob/master/schema/workbook.json"
  })
}

resource "azurerm_application_insights_workbook" "showback" {
  count = var.showback_workbook == null ? 0 : 1

  # Workbook names are GUIDs: derived from the component's name, so every plan computes the same one.
  name                = uuidv5("url", "https://aiplz/${var.application_insights_name}/workbooks/showback")
  display_name        = var.showback_workbook.display_name
  location            = var.location
  resource_group_name = var.resource_group_name
  source_id           = lower(azurerm_application_insights.this.id)
  category            = "workbook"
  data_json           = local.workbook_json
  tags                = var.tags
}
