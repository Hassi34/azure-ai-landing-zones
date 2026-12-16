# Azure rights of the persona groups (guide page 06, "Persona groups and their rights"): standing read roles
# only; every change goes through a pipeline. Granted here because the bootstrap is the one run with the right to
# assign roles at subscription scope.

locals {
  persona_role_assignments = merge(
    {
      "platform_engineers/reader/subscription" = {
        group = "platform_engineers", role = "Reader", scope = local.subscription_scope
      }
      "security/reader/subscription" = {
        group = "security", role = "Reader", scope = local.subscription_scope
      }
      "finops/cost-management-reader/subscription" = {
        group = "finops", role = "Cost Management Reader", scope = local.subscription_scope
      }
    },
    merge([
      for env in local.environments : {
        "gateway_operators/reader/gateway-${env}" = {
          group = "gateway_operators", role = "Reader", scope = local.resource_group_ids["gateway-${env}"]
        }
        # The monitoring stack creates log-aiplz-<env>-eus2 in this resource group; the role at the group covers it.
        "security/log-analytics-reader/monitoring-${env}" = {
          group = "security", role = "Log Analytics Reader", scope = local.resource_group_ids["monitoring-${env}"]
        }
      }
    ]...),
    # Each agent team reads its own resource groups (ADR-047), e.g. agent_sta_developers/reader/agent-sta-dev.
    merge([
      for code, wl in local.workloads : merge(
        {
          "${wl.developers_group}/reader/agent-${code}-shared" = {
            group = wl.developers_group, role = "Reader", scope = local.resource_group_ids["agent-${code}-shared"]
          }
        },
        {
          for env in local.environments : "${wl.developers_group}/reader/agent-${code}-${env}" => {
            group = wl.developers_group, role = "Reader", scope = local.resource_group_ids["agent-${code}-${env}"]
          }
        },
      )
    ]...),
  )
}

resource "azurerm_role_assignment" "persona" {
  for_each = local.persona_role_assignments

  scope                = each.value.scope
  role_definition_name = each.value.role
  principal_id         = local.group_object_ids[each.value.group]
  principal_type       = "Group"
  description          = "${local.persona_group_names[each.value.group]} (aiplz-platform/bootstrap, guide page 06)"
}
