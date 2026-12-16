# Look-ups by deterministic name (naming module). The agent's plan and apply identities can read both: Reader on
# rg-agent-sta-shared-eus2 and on rg-aiplz-mon-<env> (aiplz-platform bootstrap, ADR-030).

# The workload's registry, created by bootstrap (one repository per container agent): AcrPull for each agent's
# identity (template), image pulls (container-agents.tf).
data "azurerm_container_registry" "shared" {
  name                = local.names.container_registry
  resource_group_name = local.names.shared_resource_group
}

# The platform's App Insights (ADR-031: app telemetry goes there), handed to the template, which grants the app
# identities Monitoring Metrics Publisher on it (local authentication is off) and builds the telemetry contract; the
# connection string is only an identifier.
data "azurerm_application_insights" "platform" {
  name                = local.platform.application_insights
  resource_group_name = local.platform.resource_groups.monitoring
}
