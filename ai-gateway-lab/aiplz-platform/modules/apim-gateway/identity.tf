# The gateway's system identity calls the models, Content Safety and Language PII detection (no keys anywhere,
# ADR-008) and publishes telemetry to App Insights, whose local authentication is off. Cognitive Services User grants
# the account's data actions (Microsoft.CognitiveServices/*), which cover Language's analyze-text: the PII step of
# aiplz-gateway-config (ADR-048) needs no role of its own. verify on the first deployment: analyze-text answers 200 (T11).
locals {
  apim_principal_id = azurerm_api_management.this.identity[0].principal_id

  gateway_role_assignments = {
    foundry_openai_user = { scope = var.foundry_account_id, role = "Cognitive Services OpenAI User", why = "calls the model deployments" }
    foundry_user        = { scope = var.foundry_account_id, role = "Cognitive Services User", why = "calls Content Safety (llm-content-safety) and Language PII detection (aiplz-pii-anonymize) on the same account" }
    metrics_publisher   = { scope = var.application_insights_id, role = "Monitoring Metrics Publisher", why = "sends telemetry with Entra ID (App Insights local auth is off)" }
  }
}

resource "azurerm_role_assignment" "gateway" {
  for_each = local.gateway_role_assignments

  scope                = each.value.scope
  role_definition_name = each.value.role
  principal_id         = local.apim_principal_id
  principal_type       = "ServicePrincipal"
  description          = "${var.name} system identity ${each.value.why}."
}

# The optional de-identification service (ADR-048): its real-time endpoint needs the data action
# Microsoft.HealthDataAIServices/DeidServices/Realtime/action, which only "DeID Realtime Data User" grants (built-in
# roles, Integration: bb6577c4-ea0a-40b2-8962-ea18cb8ecd4e, a preview role, so it is named by ID). bootstrap lets the
# platform apply identity assign it (delegable_roles.platform).
resource "azurerm_role_assignment" "deid" {
  count = var.deid_service_id == null ? 0 : 1

  scope              = var.deid_service_id
  role_definition_id = "/subscriptions/${var.subscription_id}/providers/Microsoft.Authorization/roleDefinitions/bb6577c4-ea0a-40b2-8962-ea18cb8ecd4e"
  principal_id       = local.apim_principal_id
  principal_type     = "ServicePrincipal"
  description        = "${var.name} system identity calls the de-identification service (PII step, detector deid)."
}

# The optional usage pipeline (ADR-051): the gateway's logger sends one usage event per request to the event hub with
# this identity (api-management-howto-log-event-hubs: "Azure Event Hubs Data sender", on the namespace or the event
# hub; here the event hub only). bootstrap lets the platform apply identity assign it (delegable_roles.platform).
resource "azurerm_role_assignment" "usage_sender" {
  count = var.usage_event_hub == null ? 0 : 1

  scope                = var.usage_event_hub.id
  role_definition_name = "Azure Event Hubs Data Sender"
  principal_id         = local.apim_principal_id
  principal_type       = "ServicePrincipal"
  description          = "${var.name} system identity sends usage events (log-to-eventhub, usage pipeline)."
}

# aiplz-gateway-config's apply identity manages the APIs, backends, fragments and policies (data.py PIPELINE_IDS).
resource "azurerm_role_assignment" "gateway_config" {
  count = var.gateway_config_principal_id == null ? 0 : 1

  scope                = azurerm_api_management.this.id
  role_definition_name = "API Management Service Contributor"
  principal_id         = var.gateway_config_principal_id
  principal_type       = "ServicePrincipal"
  description          = "aiplz-gateway-config apply identity manages the gateway's APIs and policies."
}
