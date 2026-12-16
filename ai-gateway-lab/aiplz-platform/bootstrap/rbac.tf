# Azure rights of the pipeline identities: data.py PIPELINE_IDS plus ADR-030, the agent rights once per workload (ADR-047, ADR-052) and gateway-config's gateway-key rights on each workload (ADR-053, with rbac-gateway-keys.tf). Plan identities only read;
# apply identities write inside their own resource groups; the only delegation right is Role Based Access Control
# Administrator restricted by an ABAC condition to a short list of roles (ADR-026, AI Citadel's pattern).

locals {
  # Built-in role definition IDs (the same in every tenant). Used in the ABAC conditions, which compare GUIDs.
  role_definition_ids = {
    acr_pull                           = "7f951dda-4ed3-4680-a7ca-43fe172d538d"
    api_management_service_contributor = "312a565d-c81f-4fd8-895a-4e21e48d571c"
    azure_event_hubs_data_receiver     = "a638d3c7-ab3a-418d-83e6-5f17a39d4fde"
    azure_event_hubs_data_sender       = "2b629674-e913-4c01-ae53-ef4638d8f975"
    cognitive_services_openai_user     = "5e0bd9bd-7b93-4f28-af87-19fc36ad61bd"
    cognitive_services_user            = "a97b65f3-24c7-4388-baec-2e87135dc908"
    cosmos_db_operator                 = "230815da-be43-4aae-9cb4-875f7bd000aa"
    deid_realtime_data_user            = "bb6577c4-ea0a-40b2-8962-ea18cb8ecd4e" # preview role (built-in roles, Integration)
    key_vault_secrets_user             = "4633458b-17de-408a-b874-0445c86b69e6"
    monitoring_metrics_publisher       = "3913510d-42f4-4e42-8a64-420c390055eb"
    network_contributor                = "4d97b98b-1d4f-4787-a291-c67834d212e7"
    private_dns_zone_contributor       = "b12aa53e-6015-4669-85d0-8515ebb3ae7f"
    search_index_data_contributor      = "8ebe5a00-799e-43f5-93ac-243d3dce84a7"
    search_service_contributor         = "7ca78c08-252a-4471-8644-bb5ff32d4ba0"
    storage_blob_data_contributor      = "ba92f5b4-2d11-453d-a403-e96b0029c9fe"
    storage_blob_data_owner            = "b7e6dc6d-f1e8-4753-8033-0f276bb0955b"
  }

  # What each apply identity may assign (and remove) and why:
  # - platform: the network stack gives gateway-config's apply identity Network Contributor on the hub VNet and
  #   Private DNS Zone Contributor on the gateway zone; the gateway stack gives it API Management Service
  #   Contributor and gives the APIM identity Cognitive Services OpenAI User + Cognitive Services User on Foundry,
  #   Monitoring Metrics Publisher on App Insights (brief §5.6) and, when the optional de-identification service is
  #   on, DeID Realtime Data User on it (ADR-048). With the optional usage pipeline (ADR-051) the gateway stack gives
  #   the APIM identity Azure Event Hubs Data Sender on the usage event hub, and the monitoring stack gives the usage
  #   ledger function's identity Azure Event Hubs Data Receiver on it, Storage Blob Data Owner on its own storage
  #   account and Monitoring Metrics Publisher on the DCR and App Insights.
  # - agent: AcrPull for its agents' identities on its registry, Network Contributor for gateway-config on its VNet (ADR-026),
  #   and, for a Foundry project in the standard setup (ADR-050), the project identity's roles on the landing zone's own
  #   agent-state stores: Cosmos DB Operator, Storage Blob Data Contributor, Search Index Data Contributor and Search
  #   Service Contributor. No Cognitive Services role: a workload team can never grant itself data access to an AI account.
  # - agent_monitoring: Monitoring Metrics Publisher for its agents' identities on the platform App Insights, which keeps
  #   local authentication off (ADR-030).
  # - gwcfg_workload: gateway-config's apply identity on each workload's resource group (ADR-053): Key Vault Secrets
  #   User only, which the onboarding state gives an agent's identity on its own gateway key (rbac-gateway-keys.tf).
  delegable_roles = {
    platform = [
      "api_management_service_contributor",
      "azure_event_hubs_data_receiver",
      "azure_event_hubs_data_sender",
      "cognitive_services_openai_user",
      "cognitive_services_user",
      "deid_realtime_data_user",
      "monitoring_metrics_publisher",
      "network_contributor",
      "private_dns_zone_contributor",
      "storage_blob_data_owner",
    ]
    agent = [
      "acr_pull",
      "cosmos_db_operator",
      "network_contributor",
      "search_index_data_contributor",
      "search_service_contributor",
      "storage_blob_data_contributor",
    ]
    agent_monitoring = ["monitoring_metrics_publisher"]
    gwcfg_workload   = ["key_vault_secrets_user"]
  }

  # Condition style copied from AI Citadel's bootstrap (citadel.md §7), turned from a deny-list of privileged roles
  # into an allow-list, as Microsoft's "Constrain roles" example does: writing or deleting a role assignment is
  # allowed only when its role is in the list.
  delegation_conditions = {
    for name, roles in local.delegable_roles : name => <<-EOT
      (
       (
        !(ActionMatches{'Microsoft.Authorization/roleAssignments/write'})
       )
       OR
       (
        @Request[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {${join(", ", [for r in roles : local.role_definition_ids[r]])}}
       )
      )
      AND
      (
       (
        !(ActionMatches{'Microsoft.Authorization/roleAssignments/delete'})
       )
       OR
       (
        @Resource[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {${join(", ", [for r in roles : local.role_definition_ids[r]])}}
       )
      )
    EOT
  }

  # Key: <identity>/<role>/<scope>. `delegation` names an entry of delegation_conditions (null = unconditioned).
  pipeline_role_assignments = merge([
    for env in local.environments : merge(
      # Every identity reads its environment's lab-state tag (ADR-029), whatever its other rights are.
      {
        for id, v in local.pipeline_identities : "${id}/reader/network-${env}" => {
          identity = id, role = "Reader", scope = local.resource_group_ids["network-${env}"], delegation = null
        } if v.environment == env
      },
      {
        # ---- aiplz-platform
        "platform-plan-${env}/reader/subscription" = {
          identity = "platform-plan-${env}", role = "Reader", scope = local.subscription_scope, delegation = null
        }
        "platform-plan-${env}/blob-reader/state" = {
          identity = "platform-plan-${env}", role = "Storage Blob Data Reader", scope = local.state_container_scopes.platform, delegation = null
        }
        "platform-apply-${env}/blob-contributor/state" = {
          identity = "platform-apply-${env}", role = "Storage Blob Data Contributor", scope = local.state_container_scopes.platform, delegation = null
        }

        # ---- aiplz-gateway-config (its rights on the APIM, the hub VNet and the gateway DNS zone are granted by the
        # platform's network and gateway stacks, which create those resources; on each landing zone's VNet by the template)
        "gwcfg-plan-${env}/reader/subscription" = {
          identity = "gwcfg-plan-${env}", role = "Reader", scope = local.subscription_scope, delegation = null
        }
        "gwcfg-plan-${env}/blob-reader/state" = {
          identity = "gwcfg-plan-${env}", role = "Storage Blob Data Reader", scope = local.state_container_scopes.gwcfg, delegation = null
        }
        "gwcfg-apply-${env}/reader/subscription" = {
          identity = "gwcfg-apply-${env}", role = "Reader", scope = local.subscription_scope, delegation = null
        }
        "gwcfg-apply-${env}/blob-contributor/state" = {
          identity = "gwcfg-apply-${env}", role = "Storage Blob Data Contributor", scope = local.state_container_scopes.gwcfg, delegation = null
        }
      },
      # ---- aiplz-platform apply: Contributor + conditioned RBAC Administrator on the four platform resource groups
      merge([
        for rg in ["network", "monitoring", "ai-services", "gateway"] : {
          "platform-apply-${env}/contributor/${rg}-${env}" = {
            identity = "platform-apply-${env}", role = "Contributor", scope = local.resource_group_ids["${rg}-${env}"], delegation = null
          }
          "platform-apply-${env}/rbac-admin/${rg}-${env}" = {
            identity = "platform-apply-${env}", role = "Role Based Access Control Administrator", scope = local.resource_group_ids["${rg}-${env}"], delegation = "platform"
          }
        }
      ]...),
      # ---- each agent workload (ADR-047, ADR-052): its own resource groups, registry and state container. Keys name the workload,
      # e.g. agent-sta-apply-dev/contributor/agent-sta-dev.
      merge([
        for code in keys(local.workloads) : {
          "agent-${code}-plan-${env}/reader/agent-${code}-${env}" = {
            identity = "agent-${code}-plan-${env}", role = "Reader", scope = local.resource_group_ids["agent-${code}-${env}"], delegation = null
          }
          "agent-${code}-plan-${env}/reader/agent-${code}-shared" = {
            identity = "agent-${code}-plan-${env}", role = "Reader", scope = local.resource_group_ids["agent-${code}-shared"], delegation = null
          }
          "agent-${code}-plan-${env}/reader/monitoring-${env}" = {
            identity = "agent-${code}-plan-${env}", role = "Reader", scope = local.resource_group_ids["monitoring-${env}"], delegation = null
          }
          "agent-${code}-plan-${env}/blob-reader/state" = {
            identity = "agent-${code}-plan-${env}", role = "Storage Blob Data Reader", scope = local.state_container_scopes["agent-${code}"], delegation = null
          }
          "agent-${code}-apply-${env}/contributor/agent-${code}-${env}" = {
            identity = "agent-${code}-apply-${env}", role = "Contributor", scope = local.resource_group_ids["agent-${code}-${env}"], delegation = null
          }
          "agent-${code}-apply-${env}/rbac-admin/agent-${code}-${env}" = {
            identity = "agent-${code}-apply-${env}", role = "Role Based Access Control Administrator", scope = local.resource_group_ids["agent-${code}-${env}"], delegation = "agent"
          }
          "agent-${code}-apply-${env}/rbac-admin/registry" = {
            identity = "agent-${code}-apply-${env}", role = "Role Based Access Control Administrator", scope = azurerm_container_registry.agent[code].id, delegation = "agent"
          }
          "agent-${code}-apply-${env}/acr-push/registry" = {
            identity = "agent-${code}-apply-${env}", role = "AcrPush", scope = azurerm_container_registry.agent[code].id, delegation = null
          }
          "agent-${code}-apply-${env}/reader/agent-${code}-shared" = {
            identity = "agent-${code}-apply-${env}", role = "Reader", scope = local.resource_group_ids["agent-${code}-shared"], delegation = null
          }
          "agent-${code}-apply-${env}/reader/monitoring-${env}" = {
            identity = "agent-${code}-apply-${env}", role = "Reader", scope = local.resource_group_ids["monitoring-${env}"], delegation = null
          }
          "agent-${code}-apply-${env}/rbac-admin/monitoring-${env}" = {
            identity = "agent-${code}-apply-${env}", role = "Role Based Access Control Administrator", scope = local.resource_group_ids["monitoring-${env}"], delegation = "agent_monitoring"
          }
          "agent-${code}-apply-${env}/blob-contributor/state" = {
            identity = "agent-${code}-apply-${env}", role = "Storage Blob Data Contributor", scope = local.state_container_scopes["agent-${code}"], delegation = null
          }
          # gateway-config's onboarding state gives each agent's identity Key Vault Secrets User on its own gateway key
          # (ADR-053); its other rights on this resource group are in rbac-gateway-keys.tf.
          "gwcfg-apply-${env}/rbac-admin/agent-${code}-${env}" = {
            identity = "gwcfg-apply-${env}", role = "Role Based Access Control Administrator", scope = local.resource_group_ids["agent-${code}-${env}"], delegation = "gwcfg_workload"
          }
        }
      ]...),
    )
  ]...)

  # The governance stack (subscription-wide policy assignments and the budget) is applied with the prod platform
  # connections only (brief §5.11, ADR-030).
  governance_role_assignments = {
    "platform-apply-prod/resource-policy-contributor/subscription" = {
      identity = "platform-apply-prod", role = "Resource Policy Contributor", scope = local.subscription_scope, delegation = null
    }
    "platform-apply-prod/cost-management-contributor/subscription" = {
      identity = "platform-apply-prod", role = "Cost Management Contributor", scope = local.subscription_scope, delegation = null
    }
  }

  all_pipeline_role_assignments = merge(local.pipeline_role_assignments, local.governance_role_assignments)
}

resource "azurerm_role_assignment" "pipeline" {
  for_each = local.all_pipeline_role_assignments

  scope                            = each.value.scope
  role_definition_name             = each.value.role
  principal_id                     = azurerm_user_assigned_identity.pipeline[each.value.identity].principal_id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true # the identity was created moments ago; Entra replication may lag
  condition                        = each.value.delegation == null ? null : local.delegation_conditions[each.value.delegation]
  condition_version                = each.value.delegation == null ? null : "2.0"
  description                      = "${local.pipeline_identities[each.value.identity].service_connection_name} (aiplz-platform/bootstrap, ADR-030)"
}

# The owner (whoever runs the bootstrap with `az login`) is the only principal with data rights on the bootstrap's
# own state (ADR-030); pipelines never read it.
data "azurerm_client_config" "current" {}

resource "azurerm_role_assignment" "owner_bootstrap_state" {
  scope                = local.state_container_scopes.bootstrap
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = data.azurerm_client_config.current.object_id
  description          = "Bootstrap operator: the bootstrap's own state (aiplz-platform/bootstrap, ADR-030)"
}

# Data-plane role assignments take minutes to take effect. Waiting here means the state migration of guide step 2.3
# and the first pipeline runs do not meet 403 AuthorizationPermissionMismatch (Citadel waits 120 s too).
resource "time_sleep" "rbac_propagation" {
  create_duration = var.rbac_propagation_wait

  triggers = {
    owner_state = azurerm_role_assignment.owner_bootstrap_state.id
  }

  depends_on = [azurerm_role_assignment.pipeline]
}
