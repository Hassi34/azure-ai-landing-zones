# =============================================================================
# Tracing by default (ADR-049): every agent of the landing zone sends its OpenTelemetry to the platform's App Insights
# (appi-aiplz-<env>-eus2: workspace-based, local authentication off), so each agent's spans and the gateway's masked
# prompt and completion traces land in the central workspace as one transaction. The template owns the telemetry
# contract: each container agent identity's Monitoring Metrics Publisher role on App Insights, and telemetry_env, the
# environment every container must set. Message content stays off in the agents' own spans (ENABLE_SENSITIVE_DATA=
# false): inside an agent the text is the unmasked original; only the gateway logs it, masked (aiplz-gateway-config
# ADR-048).
# =============================================================================

# Entra-authenticated ingestion (App Insights accepts no key). Allowed for the workload's apply identity by its
# conditioned RBAC Administrator on the monitoring resource group (bootstrap delegation "agent_monitoring", ADR-030).
# It stays while the runtime is off: the identity outlives the agent's app.
resource "azurerm_role_assignment" "agent_telemetry" {
  for_each = local.container_agents

  scope                            = var.application_insights.id
  role_definition_name             = "Monitoring Metrics Publisher"
  principal_id                     = azurerm_user_assigned_identity.agent[each.key].principal_id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
  description                      = "${local.agent_names[each.key].identity}: OpenTelemetry ingestion into ${basename(var.application_insights.id)} (Entra auth, ADR-049)."
}

locals {
  # OTEL_SERVICE_NAME is each container's own (the agent name); everything else is the same for every agent of the
  # landing zone, which service.namespace names.
  telemetry_env = {
    APPLICATIONINSIGHTS_CONNECTION_STRING = var.application_insights.connection_string
    ENABLE_INSTRUMENTATION                = "true"
    ENABLE_SENSITIVE_DATA                 = "false"
    OTEL_RESOURCE_ATTRIBUTES              = "deployment.environment=${var.environment},service.namespace=${local.base}"
  }
}
