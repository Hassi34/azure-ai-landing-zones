# Custom plan role (AI Citadel's "Terraform Plan Reader", citadel.md §7): Reader cannot refresh every resource a
# state holds, because the azurerm provider reads some secrets during refresh (APIM tenant and named-value secrets,
# Log Analytics shared keys, Container App and job secrets, Cognitive Services keys; with the optional usage pipeline,
# ADR-051, the function app's settings, the storage account's and the Event Hubs namespace's keys, all of them unusable
# there: shared key and local authentication are off). The plan identities get
# `*/read` plus exactly those list actions, on the resource groups whose state they plan (ADR-030), so the gateway,
# monitoring and agent plans refresh without 403.

resource "azurerm_role_definition" "plan_reader" {
  name        = "aiplz Terraform Plan Reader"
  scope       = local.subscription_scope
  description = "Read-only Terraform plan identity of the AI gateway lab: */read plus the list actions the azurerm provider calls while refreshing state (aiplz-platform/bootstrap, ADR-030)."

  permissions {
    actions = [
      "*/read",
      "Microsoft.ApiManagement/service/*/listSecrets/action",
      "Microsoft.ApiManagement/service/namedValues/listValue/action",
      "Microsoft.OperationalInsights/workspaces/sharedKeys/action",
      "Microsoft.App/containerApps/listSecrets/action",
      "Microsoft.App/jobs/listSecrets/action",
      "Microsoft.CognitiveServices/accounts/listKeys/action",
      "Microsoft.Web/sites/config/list/action",
      "Microsoft.Storage/storageAccounts/listKeys/action",
      "Microsoft.EventHub/namespaces/authorizationRules/listKeys/action",
    ]
    not_actions = []
  }

  assignable_scopes = [local.subscription_scope]
}

locals {
  plan_reader_scopes = merge([
    for env in local.environments : merge(
      { for rg in ["network", "monitoring", "ai-services", "gateway"] : "platform-plan-${env}/plan-reader/${rg}-${env}" => { identity = "platform-plan-${env}", scope = local.resource_group_ids["${rg}-${env}"] } },
      { "gwcfg-plan-${env}/plan-reader/gateway-${env}" = { identity = "gwcfg-plan-${env}", scope = local.resource_group_ids["gateway-${env}"] } },
      {
        for code in keys(local.workloads) : "agent-${code}-plan-${env}/plan-reader/agent-${code}-${env}" => {
          identity = "agent-${code}-plan-${env}", scope = local.resource_group_ids["agent-${code}-${env}"]
        }
      },
    )
  ]...)
}

resource "azurerm_role_assignment" "plan_reader" {
  for_each = local.plan_reader_scopes

  scope                            = each.value.scope
  role_definition_id               = azurerm_role_definition.plan_reader.role_definition_resource_id
  principal_id                     = azurerm_user_assigned_identity.pipeline[each.value.identity].principal_id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
  description                      = "${local.pipeline_identities[each.value.identity].service_connection_name}: plan refresh (aiplz-platform/bootstrap, ADR-030)"
}
