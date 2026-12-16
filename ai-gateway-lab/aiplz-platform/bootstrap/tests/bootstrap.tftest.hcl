# Plan-only tests with mocked providers: no Azure, Entra or Azure DevOps access (brief §2, "Tested offline").

mock_provider "azurerm" {
  mock_data "azurerm_client_config" {
    defaults = {
      object_id       = "11111111-1111-1111-1111-111111111111"
      tenant_id       = "00000000-0000-0000-0000-00000000aaaa"
      subscription_id = "00000000-0000-0000-0000-000000000001"
    }
  }
}

mock_provider "time" {}

mock_provider "azuread" {
  mock_data "azuread_application_published_app_ids" {
    defaults = {
      result = { MicrosoftGraph = "00000003-0000-0000-c000-000000000000" }
    }
  }

  mock_data "azuread_service_principal" {
    defaults = {
      object_id = "22222222-2222-2222-2222-222222222222"
      app_role_ids = {
        "Application.ReadWrite.OwnedBy" = "18a4783c-866b-4cc7-a460-3d5e5662c884"
        "Application.Read.All"          = "9a5d68dd-52b0-4cc2-bd40-abcf44ac3a30"
      }
    }
  }
}

mock_provider "azuredevops" {
  mock_data "azuredevops_group" {
    defaults = {
      descriptor = "vssgp.mock"
    }
  }

  mock_data "azuredevops_agent_queue" {
    defaults = {
      id = 7
    }
  }

  mock_data "azuredevops_identity_user" {
    defaults = {
      descriptor         = "Microsoft.TeamFoundation.ServiceIdentity;mock"
      subject_descriptor = "svc.mock"
    }
  }
}

# Project IDs known at plan time, so the tests can check which project every Azure DevOps object lands in.
override_resource {
  target          = azuredevops_project.lab
  override_during = plan
  values          = { id = "00000000-0000-0000-0000-00000000d000" }
}

override_resource {
  target          = azuredevops_project.workload["sta"]
  override_during = plan
  values          = { id = "00000000-0000-0000-0000-00000000d001" }
}

variables {
  tenant_id            = "00000000-0000-0000-0000-00000000aaaa"
  subscription_id      = "00000000-0000-0000-0000-000000000001"
  azure_devops_org_url = "https://dev.azure.com/contoso-test"
  persona_group_object_ids = {
    platform_engineers = "00000000-0000-0000-0000-0000000000a1"
    gateway_operators  = "00000000-0000-0000-0000-0000000000a2"
    security           = "00000000-0000-0000-0000-0000000000a4"
    finops             = "00000000-0000-0000-0000-0000000000a5"
  }
  agent_workloads = {
    sta = {
      repository_name            = "agent-staff-assistant"
      developers_group_object_id = "00000000-0000-0000-0000-0000000000a3"
    }
  }
  # Pinned here because terraform test also reads a local, git-ignored bootstrap.auto.tfvars: after guide step 2.4
  # it says true, and the tests must give the same result on a laptop as in CI.
  enable_branch_policies        = false
  approvals_require_every_group = false
}

run "names_follow_the_naming_module" {
  command = plan

  assert {
    condition     = output.name_suffix == substr(sha256("00000000-0000-0000-0000-000000000001/aiplz"), 0, 5)
    error_message = "The suffix must be derived from the subscription ID exactly as modules/naming does (ADR-032)."
  }

  assert {
    condition = toset([for rg in azurerm_resource_group.this : rg.name]) == toset([
      "rg-aiplz-tfstate-eus2", "rg-aiplz-cicd-eus2", "rg-agent-sta-shared-eus2",
      "rg-aiplz-mon-dev-eus2", "rg-aiplz-ai-dev-eus2", "rg-aiplz-gw-dev-eus2", "rg-agent-sta-dev-eus2",
      "rg-aiplz-mon-prod-eus2", "rg-aiplz-ai-prod-eus2", "rg-aiplz-gw-prod-eus2", "rg-agent-sta-prod-eus2",
    ])
    error_message = "Resource groups differ from brief §5.1."
  }

  assert {
    condition     = azurerm_resource_group.network["dev"].name == "rg-aiplz-net-dev-eus2" && azurerm_resource_group.network["prod"].name == "rg-aiplz-net-prod-eus2"
    error_message = "Network resource groups differ from brief §5.1."
  }

  assert {
    condition     = alltrue([for rg in azurerm_resource_group.network : rg.tags["lab-state"] == "down"])
    error_message = "Both environments must start down (lab-state = down, ADR-029)."
  }

  assert {
    condition     = azurerm_storage_account.state.name == "staiplztf${output.name_suffix}" && length(azurerm_storage_account.state.name) <= 24
    error_message = "State account name must be staiplztf<sfx> and at most 24 characters."
  }

  assert {
    condition     = toset(values(local.state_containers)) == toset(["tfstate-bootstrap", "tfstate-platform", "tfstate-gateway-config", "tfstate-agent-sta"])
    error_message = "State containers differ from brief §5.2."
  }

  assert {
    condition     = azurerm_container_registry.agent["sta"].name == "cragentsta${output.name_suffix}"
    error_message = "Registry name must be cragentsta<sfx>."
  }

  assert {
    condition = toset([for i in azurerm_user_assigned_identity.pipeline : i.name]) == toset([
      "id-aiplz-platform-plan-dev", "id-aiplz-platform-apply-dev", "id-aiplz-platform-plan-prod", "id-aiplz-platform-apply-prod",
      "id-aiplz-gwcfg-plan-dev", "id-aiplz-gwcfg-apply-dev", "id-aiplz-gwcfg-plan-prod", "id-aiplz-gwcfg-apply-prod",
      "id-agent-sta-plan-dev", "id-agent-sta-apply-dev", "id-agent-sta-plan-prod", "id-agent-sta-apply-prod",
    ])
    error_message = "Pipeline identity names differ from data.py PIPELINE_IDS."
  }

  assert {
    condition     = alltrue([for i in azurerm_user_assigned_identity.pipeline : i.resource_group_name == "rg-aiplz-cicd-eus2"])
    error_message = "Pipeline identities live in rg-aiplz-cicd-eus2."
  }

  assert {
    condition = toset([for sc in azuredevops_serviceendpoint_azurerm.pipeline : sc.service_endpoint_name]) == toset([
      "sc-aiplz-platform-dev-plan", "sc-aiplz-platform-dev-apply", "sc-aiplz-platform-prod-plan", "sc-aiplz-platform-prod-apply",
      "sc-aiplz-gateway-config-dev-plan", "sc-aiplz-gateway-config-dev-apply", "sc-aiplz-gateway-config-prod-plan", "sc-aiplz-gateway-config-prod-apply",
      "sc-agent-staff-assistant-dev-plan", "sc-agent-staff-assistant-dev-apply", "sc-agent-staff-assistant-prod-plan", "sc-agent-staff-assistant-prod-apply",
    ])
    error_message = "Service connection names differ from data.py PIPELINE_IDS."
  }

  assert {
    condition = toset([for e in azuredevops_environment.this : e.name]) == toset([
      "aiplz-platform-dev", "aiplz-platform-prod", "aiplz-gateway-config-dev", "aiplz-gateway-config-prod",
      "agent-staff-assistant-dev", "agent-staff-assistant-prod",
    ])
    error_message = "Azure DevOps environments differ from data.py ADO_ENVS."
  }

  assert {
    condition     = alltrue([for k, f in azurerm_federated_identity_credential.ado : f.name == "ado-${local.pipeline_identities[k].service_connection_name}" && toset(f.audience) == toset(["api://AzureADTokenExchange"])])
    error_message = "Each federated credential is named after its service connection and uses the token-exchange audience."
  }
}

run "counts" {
  command = plan

  assert {
    condition     = length(azurerm_user_assigned_identity.pipeline) == 12 && length(azurerm_federated_identity_credential.ado) == 12
    error_message = "Expected 12 identities, each with one federated credential."
  }

  assert {
    condition     = length(azuredevops_serviceendpoint_azurerm.pipeline) == 12 && alltrue([for sc in azuredevops_serviceendpoint_azurerm.pipeline : sc.service_endpoint_authentication_scheme == "WorkloadIdentityFederation"])
    error_message = "Expected 12 workload-identity-federation service connections."
  }

  assert {
    condition     = length(azuredevops_environment.this) == 6
    error_message = "Expected 6 Azure DevOps environments."
  }

  assert {
    condition     = length(azuredevops_build_definition.pipeline) == 10
    error_message = "Expected the 6 platform-project pipelines and the workload's ci, cd, up and down."
  }

  assert {
    condition     = alltrue([for k, p in azuredevops_build_definition.pipeline : p.repository[0].yml_path == "pipelines/${k}.yml" && p.ci_trigger[0].use_yaml])
    error_message = "Each pipeline's YAML is pipelines/<pipeline name>.yml in its repository, with its triggers in YAML."
  }

  assert {
    condition     = length(azuredevops_git_repository.this) == 3 && length(azurerm_storage_container.state) == 4
    error_message = "Expected 3 repositories and 4 state containers."
  }

  assert {
    condition     = length(azuredevops_check_approval.prod) == 3 && alltrue([for k, c in azuredevops_check_approval.prod : endswith(local.ado_environments["${k}-prod"].name, "-prod")])
    error_message = "Approvals only on the three -prod environments."
  }

  assert {
    condition     = toset(keys(azuredevops_check_branch_control.prod_apply)) == toset(["platform-apply-prod", "gwcfg-apply-prod", "agent-sta-apply-prod"])
    error_message = "Branch control on the three prod apply connections only."
  }

  assert {
    condition = alltrue([for k, c in azuredevops_check_branch_control.prod_apply : !c.verify_branch_protection && c.allowed_branches == (
      k == "platform-apply-prod" ? "refs/heads/main" : "refs/heads/main,refs/heads/release/*"
    )])
    error_message = "Branch control allows main, plus aiplz-platform's release branches (the templates, ADR-054) for gateway-config and agents; protection is verified only once branch policies exist."
  }

  assert {
    condition     = length(azuread_app_role_assignment.graph) == 6
    error_message = "Expected Application.Read.All for both platform plan identities and Read.All + ReadWrite.OwnedBy for both platform apply identities."
  }
}

run "variable_groups_follow_brief_5_4" {
  command = plan

  assert {
    condition = alltrue([
      for p in ["platform", "sta"] : toset([for v in azuredevops_variable_group.common[p].variable : v.name]) == toset([
        "TENANT_ID", "SUBSCRIPTION_ID", "LOCATION", "NAME_SUFFIX", "STATE_RESOURCE_GROUP", "STATE_STORAGE_ACCOUNT",
        "TERRAFORM_VERSION", "ADO_ORG_URL", "ADO_PROJECT",
      ])
    ])
    error_message = "vg-aiplz-common differs from brief §5.4 in a project."
  }

  assert {
    condition     = one([for v in azuredevops_variable_group.common["platform"].variable : v.value if v.name == "TERRAFORM_VERSION"]) == "1.14.5"
    error_message = "TERRAFORM_VERSION must come from .terraform-version (1.14.5)."
  }

  assert {
    condition = (
      one([for v in azuredevops_variable_group.common["platform"].variable : v.value if v.name == "ADO_PROJECT"]) == "ai-platform" &&
      one([for v in azuredevops_variable_group.common["sta"].variable : v.value if v.name == "ADO_PROJECT"]) == "agent-sta"
    )
    error_message = "ADO_PROJECT is the project the variable group lives in."
  }

  assert {
    condition = alltrue([
      for env in ["dev", "prod"] : toset([for v in azuredevops_variable_group.environment["platform-${env}"].variable : v.name]) == toset(concat(
        ["ENVIRONMENT", "GWCFG_APPLY_PRINCIPAL_ID"],
        flatten([for n in ["PLATFORM_PLAN", "PLATFORM_APPLY", "GWCFG_PLAN", "GWCFG_APPLY"] : ["${n}_SERVICE_CONNECTION_ID", "${n}_CLIENT_ID"]]),
      ))
    ])
    error_message = "The platform project's vg-aiplz-<env> holds the platform and gateway-config connections only (no agent)."
  }

  assert {
    condition = alltrue([
      for env in ["dev", "prod"] : toset([for v in azuredevops_variable_group.environment["sta-${env}"].variable : v.name]) == toset(concat(
        ["ENVIRONMENT", "GWCFG_APPLY_PRINCIPAL_ID", "AGENT_STA_APPLY_PRINCIPAL_ID"],
        flatten([for n in ["AGENT_STA_PLAN", "AGENT_STA_APPLY"] : ["${n}_SERVICE_CONNECTION_ID", "${n}_CLIENT_ID"]]),
      ))
    ])
    error_message = "An agent project's vg-aiplz-<env> holds its own connections, its apply principal and gateway-config's."
  }

  assert {
    condition = (
      toset([for g in azuredevops_variable_group.common : g.name]) == toset(["vg-aiplz-common"]) &&
      alltrue([for k, g in azuredevops_variable_group.environment : g.name == "vg-aiplz-${endswith(k, "-prod") ? "prod" : "dev"}"]) &&
      length(azuredevops_variable_group.common) == 2 && length(azuredevops_variable_group.environment) == 4
    )
    error_message = "Every project has the same three variable group names, so the pipeline YAML is the same everywhere."
  }

  assert {
    condition     = alltrue([for g in concat(values(azuredevops_variable_group.common), values(azuredevops_variable_group.environment)) : !g.allow_access])
    error_message = "Variable groups are open only to authorised pipelines."
  }
}

run "rights_follow_adr_030" {
  command = plan

  assert {
    condition = alltrue([
      for k, ra in azurerm_role_assignment.pipeline : contains(["Reader", "Storage Blob Data Reader"], ra.role_definition_name)
      if strcontains(k, "-plan-")
    ])
    error_message = "Plan identities may only read (Reader, Storage Blob Data Reader)."
  }

  assert {
    condition     = length([for k in keys(azurerm_role_assignment.pipeline) : k if strcontains(k, "/reader/network-")]) == 12
    error_message = "All 12 identities read their environment's network resource group (the lab-state tag, ADR-029)."
  }

  assert {
    condition     = toset([for k in keys(azurerm_role_assignment.pipeline) : k if !startswith(k, "platform-apply-prod/") && strcontains(k, "/subscription") && !strcontains(k, "/reader/")]) == toset([])
    error_message = "Only the prod platform apply identity holds write roles on the subscription."
  }

  assert {
    condition = toset([for k in keys(azurerm_role_assignment.pipeline) : k if startswith(k, "platform-apply-prod/") && endswith(k, "/subscription")]) == toset([
      "platform-apply-prod/resource-policy-contributor/subscription", "platform-apply-prod/cost-management-contributor/subscription",
    ])
    error_message = "Governance rights: Resource Policy Contributor + Cost Management Contributor for the prod platform apply identity."
  }

  assert {
    condition     = length(azurerm_role_assignment.pipeline) == 70
    error_message = "Unexpected number of pipeline role assignments (34 per environment + 2 governance)."
  }

  assert {
    condition = toset(keys(azurerm_role_assignment.plan_reader)) == toset(flatten([
      for env in ["dev", "prod"] : concat(
        [for rg in ["network", "monitoring", "ai-services", "gateway"] : "platform-plan-${env}/plan-reader/${rg}-${env}"],
        ["gwcfg-plan-${env}/plan-reader/gateway-${env}", "agent-sta-plan-${env}/plan-reader/agent-sta-${env}"],
      )
    ]))
    error_message = "The custom plan role goes to the plan identities on the resource groups whose state they plan."
  }

  assert {
    condition = (
      contains(azurerm_role_definition.plan_reader.permissions[0].actions, "*/read") &&
      length([for a in azurerm_role_definition.plan_reader.permissions[0].actions : a if !endswith(a, "/read") && !endswith(a, "listSecrets/action") && !endswith(a, "listValue/action") && !endswith(a, "sharedKeys/action") && !endswith(a, "listKeys/action") && a != "Microsoft.Web/sites/config/list/action"]) == 0
    )
    error_message = "The plan role may only read and list the secrets the provider reads during refresh: no write, delete or other action."
  }

  assert {
    condition     = alltrue([for k, ra in azurerm_role_assignment.pipeline : ra.principal_type == "ServicePrincipal"])
    error_message = "Pipeline role assignments target managed identities."
  }

  assert {
    condition     = azurerm_role_assignment.owner_bootstrap_state.principal_id == "11111111-1111-1111-1111-111111111111" && azurerm_role_assignment.owner_bootstrap_state.role_definition_name == "Storage Blob Data Contributor"
    error_message = "Only the operator gets data rights on the bootstrap's own state."
  }

  assert {
    condition     = length(azurerm_role_assignment.persona) == 10 && alltrue([for ra in azurerm_role_assignment.persona : contains(["Reader", "Cost Management Reader", "Log Analytics Reader"], ra.role_definition_name)])
    error_message = "Persona groups get standing read roles only (guide page 06)."
  }
}

# ADR-053: gateway-config writes the workload's gateway keys, never reads them; workloads recover a soft-deleted vault.
run "gateway_recovery_rights" {
  command = plan

  assert {
    condition = (
      toset(keys(azurerm_role_assignment.deleted_api_management_reader)) == toset(["platform-apply-dev/deleted-api-management-reader/subscription", "platform-apply-prod/deleted-api-management-reader/subscription"]) &&
      alltrue([for ra in azurerm_role_assignment.deleted_api_management_reader : ra.scope == local.subscription_scope]) &&
      one(azurerm_role_definition.deleted_api_management_reader.permissions[0].actions) == "Microsoft.ApiManagement/locations/deletedservices/read" &&
      try(length(azurerm_role_definition.deleted_api_management_reader.permissions[0].data_actions), 0) == 0
    )
    error_message = "Each environment's platform apply identity may read deleted API Management services (and nothing else) at subscription scope, so lab-up recovers the gateway lab-down deleted (ADR-035)."
  }
}

run "gateway_key_rights" {
  command = plan

  assert {
    condition = (
      toset(keys(azurerm_role_assignment.gateway_key_writer)) == toset(["gwcfg-apply-dev/gateway-key-writer/agent-sta-dev", "gwcfg-apply-prod/gateway-key-writer/agent-sta-prod"]) &&
      local.gateway_key_writer_scopes["gwcfg-apply-dev/gateway-key-writer/agent-sta-dev"].identity == "gwcfg-apply-dev" &&
      local.gateway_key_writer_scopes["gwcfg-apply-prod/gateway-key-writer/agent-sta-prod"].identity == "gwcfg-apply-prod" &&
      local.resource_groups["agent-sta-prod"].name == "rg-agent-sta-prod-eus2"
    )
    error_message = "The Gateway Key Writer role goes to each environment's gateway-config apply identity on the workload's resource group of that environment."
  }
  assert {
    condition = (
      toset(azurerm_role_definition.gateway_key_writer.permissions[0].actions) == toset([
        "Microsoft.KeyVault/vaults/read", "Microsoft.KeyVault/vaults/secrets/read", "Microsoft.KeyVault/vaults/secrets/write",
        "Microsoft.CognitiveServices/accounts/read", "Microsoft.CognitiveServices/accounts/projects/read",
        "Microsoft.CognitiveServices/accounts/projects/connections/read", "Microsoft.CognitiveServices/accounts/projects/connections/write",
        "Microsoft.CognitiveServices/accounts/projects/connections/delete",
      ]) &&
      try(length(azurerm_role_definition.gateway_key_writer.permissions[0].data_actions), 0) == 0
    )
    error_message = "Gateway Key Writer writes secrets and project connections through the management plane only: no data action, so it never reads a secret's value."
  }
  assert {
    condition = (
      toset(keys(azurerm_role_assignment.deleted_key_vault_reader)) == toset(["agent-sta-apply-dev/deleted-key-vault-reader/subscription", "agent-sta-apply-prod/deleted-key-vault-reader/subscription"]) &&
      alltrue([for ra in azurerm_role_assignment.deleted_key_vault_reader : ra.scope == local.subscription_scope]) &&
      one(azurerm_role_definition.deleted_key_vault_reader.permissions[0].actions) == "Microsoft.KeyVault/locations/deletedVaults/read"
    )
    error_message = "Each workload's apply identity may read deleted vaults (and nothing else) at subscription scope, so azurerm recovers its soft-deleted Key Vault."
  }
}

run "delegation_is_conditioned" {
  command = plan

  assert {
    condition     = length([for k, ra in azurerm_role_assignment.pipeline : k if ra.role_definition_name == "Role Based Access Control Administrator"]) == 16
    error_message = "Expected RBAC Administrator on the 4 platform RGs, on the agent RG, registry and monitoring RG, and gateway-config's on the agent RG (ADR-053), per environment."
  }

  assert {
    condition = alltrue([
      for ra in azurerm_role_assignment.pipeline : ra.condition != null && ra.condition_version == "2.0"
      if ra.role_definition_name == "Role Based Access Control Administrator"
    ])
    error_message = "Every RBAC Administrator assignment carries an ABAC condition (version 2.0)."
  }

  assert {
    condition = alltrue([
      for ra in azurerm_role_assignment.pipeline : ra.condition == null if ra.role_definition_name != "Role Based Access Control Administrator"
    ])
    error_message = "Only RBAC Administrator assignments are conditioned."
  }

  assert {
    condition = alltrue([
      for c in values(local.delegation_conditions) : !strcontains(c, "8e3af657-a8ff-443c-a75c-2fe8c4bcb635") && !strcontains(c, "18d7d88d-d35e-4fb5-a5c3-7773c20a72d9") && !strcontains(c, "f58310d9-a9f6-439a-9e8d-f62e7b41a168") && !strcontains(c, "b24988ac-6180-42a0-ab88-20f7382dd24c")
    ])
    error_message = "No condition may allow Owner, User Access Administrator, RBAC Administrator or Contributor."
  }

  assert {
    condition = (
      strcontains(local.delegation_conditions.agent, "7f951dda-4ed3-4680-a7ca-43fe172d538d") &&
      strcontains(local.delegation_conditions.agent, "4d97b98b-1d4f-4787-a291-c67834d212e7") &&
      alltrue([for g in ["230815da-be43-4aae-9cb4-875f7bd000aa", "ba92f5b4-2d11-453d-a403-e96b0029c9fe", "8ebe5a00-799e-43f5-93ac-243d3dce84a7", "7ca78c08-252a-4471-8644-bb5ff32d4ba0"] : strcontains(local.delegation_conditions.agent, g)]) &&
      length(regexall("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", local.delegation_conditions.agent)) == 12
    )
    error_message = "The agent apply identity may assign only AcrPull, Network Contributor (ADR-026) and the Foundry standard setup's store roles (Cosmos DB Operator, Storage Blob Data Contributor, Search Index Data Contributor, Search Service Contributor; ADR-050), for write and delete."
  }
  assert {
    # No Cognitive Services role (OpenAI User, User, Contributor, Azure AI User/Developer): a workload team cannot grant
    # anyone data access to an AI account (ADR-050).
    condition     = alltrue([for g in ["5e0bd9bd-7b93-4f28-af87-19fc36ad61bd", "a97b65f3-24c7-4388-baec-2e87135dc908", "25fbc0a9-bd7c-42a3-aa1a-3b75d497ee68", "53ca6127-db72-4b80-b1b0-d745d6d5456d", "64702f94-c441-49e6-a78b-ef80e0188fee"] : !strcontains(local.delegation_conditions.agent, g)])
    error_message = "The agent apply identity may not assign any Cognitive Services or Foundry role."
  }

  assert {
    condition = (
      strcontains(local.delegation_conditions.platform, "312a565d-c81f-4fd8-895a-4e21e48d571c") &&
      strcontains(local.delegation_conditions.platform, "b12aa53e-6015-4669-85d0-8515ebb3ae7f") &&
      strcontains(local.delegation_conditions.platform, "5e0bd9bd-7b93-4f28-af87-19fc36ad61bd") &&
      strcontains(local.delegation_conditions.platform, "bb6577c4-ea0a-40b2-8962-ea18cb8ecd4e")
    )
    error_message = "The platform apply identity must be able to grant APIM Service Contributor, Private DNS Zone Contributor, Cognitive Services OpenAI User and DeID Realtime Data User (the optional de-identification service, ADR-048)."
  }
  assert {
    condition = (
      strcontains(local.delegation_conditions.platform, "2b629674-e913-4c01-ae53-ef4638d8f975") &&
      strcontains(local.delegation_conditions.platform, "a638d3c7-ab3a-418d-83e6-5f17a39d4fde") &&
      strcontains(local.delegation_conditions.platform, "b7e6dc6d-f1e8-4753-8033-0f276bb0955b") &&
      length(regexall("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", local.delegation_conditions.platform)) == 20 &&
      !strcontains(local.delegation_conditions.agent, "2b629674-e913-4c01-ae53-ef4638d8f975")
    )
    error_message = "The platform apply identity may grant the usage pipeline's roles (ADR-051): Azure Event Hubs Data Sender (APIM), Data Receiver and Storage Blob Data Owner (the ledger function); ten roles, for write and delete. The agents may not."
  }

  assert {
    # ADR-053: gateway-config may give Key Vault Secrets User and nothing else on a workload's resource group; the
    # workload team may never give it (its agents' keys are granted by their onboarding states only).
    condition = (
      length(regexall("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", local.delegation_conditions.gwcfg_workload)) == 2 &&
      strcontains(local.delegation_conditions.gwcfg_workload, "4633458b-17de-408a-b874-0445c86b69e6") &&
      !strcontains(local.delegation_conditions.agent, "4633458b-17de-408a-b874-0445c86b69e6") &&
      azurerm_role_assignment.pipeline["gwcfg-apply-dev/rbac-admin/agent-sta-dev"].condition == local.delegation_conditions.gwcfg_workload &&
      local.pipeline_role_assignments["gwcfg-apply-prod/rbac-admin/agent-sta-prod"].identity == "gwcfg-apply-prod"
    )
    error_message = "gateway-config's RBAC Administrator on each workload's resource group may grant only Key Vault Secrets User (ADR-053); the workload team may not."
  }

  assert {
    condition     = strcontains(local.delegation_conditions.platform, "ActionMatches{'Microsoft.Authorization/roleAssignments/write'}") && strcontains(local.delegation_conditions.platform, "ActionMatches{'Microsoft.Authorization/roleAssignments/delete'}")
    error_message = "Conditions must constrain both writing and deleting role assignments."
  }
}

run "branch_policies_are_off_by_default" {
  command = plan

  assert {
    condition = (
      length(azuredevops_branch_policy_min_reviewers.main) == 0 &&
      length(azuredevops_branch_policy_build_validation.main) == 0 &&
      length(azuredevops_branch_policy_comment_resolution.main) == 0 &&
      length(azuredevops_branch_policy_auto_reviewers.owner) == 0 &&
      length(azuredevops_branch_policy_auto_reviewers.security) == 0
    )
    error_message = "No branch policy before the first push (guide 2.4)."
  }
}

run "branch_policies_switch_on" {
  command = plan

  variables {
    enable_branch_policies = true
  }

  assert {
    condition = (
      length(azuredevops_branch_policy_min_reviewers.main) == 3 &&
      length(azuredevops_branch_policy_build_validation.main) == 3 &&
      length(azuredevops_branch_policy_comment_resolution.main) == 3 &&
      length(azuredevops_branch_policy_auto_reviewers.owner) == 3
    )
    error_message = "Every repository gets min reviewers, comment resolution, build validation and its owner as reviewer."
  }

  assert {
    condition     = toset(keys(azuredevops_branch_policy_auto_reviewers.security)) == toset(["platform", "gwcfg"])
    error_message = "Security reviews network paths in aiplz-platform and onboarding/ in aiplz-gateway-config, nothing in an agent repository."
  }

  assert {
    condition     = azuredevops_branch_policy_auto_reviewers.security["gwcfg"].settings[0].path_filters == tolist(["/onboarding/*"])
    error_message = "Security must review /onboarding/* in aiplz-gateway-config."
  }

  assert {
    condition     = alltrue([for p in azuredevops_branch_policy_min_reviewers.main : p.settings[0].reviewer_count == 1 && p.settings[0].submitter_can_vote && p.settings[0].scope[0].repository_ref == "refs/heads/main"])
    error_message = "One reviewer on main; the submitter may approve (solo lab)."
  }

  assert {
    condition     = alltrue([for c in azuredevops_check_branch_control.prod_apply : c.verify_branch_protection])
    error_message = "With branch policies on, branch control also verifies that every branch a run uses is protected."
  }

  # ADR-054: the release branches that carry the shared templates get every policy main has; only in aiplz-platform.
  assert {
    condition = alltrue(flatten([
      for policies in [
        azuredevops_branch_policy_min_reviewers.main,
        azuredevops_branch_policy_comment_resolution.main,
        azuredevops_branch_policy_build_validation.main,
        azuredevops_branch_policy_auto_reviewers.owner,
        azuredevops_branch_policy_auto_reviewers.security,
        ] : [
        for repo, p in policies : (
          repo == "platform"
          ? length(p.settings[0].scope) == 2 && p.settings[0].scope[1].repository_ref == "refs/heads/release" && p.settings[0].scope[1].match_type == "Prefix"
          : length(p.settings[0].scope) == 1
        )
      ]
    ]))
    error_message = "Every aiplz-platform policy also covers refs/heads/release* (Prefix); no other repository's does."
  }
}

run "approvals" {
  command = plan

  assert {
    condition     = alltrue([for c in azuredevops_check_approval.prod : c.minimum_required_approvers == 1 && c.requester_can_approve && c.timeout == 1440])
    error_message = "Solo-lab default: one approval from any listed group; the requester may approve."
  }

  assert {
    condition     = alltrue([for c in azuredevops_check_approval.prod : length(c.approvers) == 2])
    error_message = "Each prod environment lists two persona groups (data.py ADO_ENVS)."
  }
}

run "four_eyes_approvals" {
  command = plan

  variables {
    approvals_require_every_group = true
  }

  assert {
    condition     = alltrue([for c in azuredevops_check_approval.prod : c.minimum_required_approvers == 0])
    error_message = "Four-eyes: every listed group must approve."
  }
}

run "pipelines_get_only_what_they_need" {
  command = plan

  assert {
    condition     = length(azuredevops_pipeline_authorization.endpoint) == 36
    error_message = "Unexpected number of service connection authorisations."
  }

  assert {
    condition = (
      toset([for k, a in local.endpoint_authorizations : a.connection if a.pipeline == "lab-down"]) ==
      toset(["platform-apply-dev", "platform-apply-prod", "gwcfg-apply-dev", "gwcfg-apply-prod"])
    )
    error_message = "lab-down uses exactly the four apply connections of the platform project's repositories."
  }

  assert {
    condition = (
      toset([for k, a in local.endpoint_authorizations : a.connection if a.pipeline == "lab-up"]) ==
      toset(flatten([for r in ["platform", "gwcfg"] : [for role in ["plan", "apply"] : [for e in ["dev", "prod"] : "${r}-${role}-${e}"]]]))
    )
    error_message = "lab-up plans and applies the platform and gateway-config: their 8 connections."
  }

  assert {
    condition = (
      toset([for k, a in local.endpoint_authorizations : a.connection if a.pipeline == "agent-staff-assistant-down"]) == toset(["agent-sta-apply-dev", "agent-sta-apply-prod"]) &&
      length([for k, a in local.endpoint_authorizations : k if a.pipeline == "agent-staff-assistant-up"]) == 4
    )
    error_message = "The workload's -down holds its two apply connections, its -up all four of its connections."
  }

  assert {
    condition     = alltrue([for k, a in local.endpoint_authorizations : strcontains(a.connection, "-plan-") if endswith(a.pipeline, "-ci")])
    error_message = "CI pipelines only plan."
  }

  assert {
    condition     = length([for k, a in local.environment_authorizations : k if contains(["lab-down", "agent-staff-assistant-down"], a.pipeline) || endswith(a.pipeline, "-ci")]) == 0
    error_message = "Teardown and CI never target an environment (no approvals, ADR-028)."
  }

  assert {
    condition     = length(azuredevops_pipeline_authorization.environment) == 12 && length(azuredevops_pipeline_authorization.repository) == 10
    error_message = "Unexpected environment or repository authorisations."
  }

  assert {
    condition     = length(azuredevops_pipeline_authorization.variable_group) == 30 && length(azuredevops_pipeline_authorization.queue) == 10
    error_message = "Every pipeline uses the three variable groups of its project and the hosted queue."
  }
}

run "platform_pipelines_reference_no_agent" {
  command = plan

  assert {
    condition = alltrue(flatten([
      for p in ["aiplz-platform-ci", "aiplz-platform-cd", "lab-up", "lab-down", "aiplz-gateway-config-ci", "aiplz-gateway-config-cd"] : [
        [for c in local.pipeline_access[p].connections : !startswith(c, "agent-")],
        [for e in local.pipeline_access[p].environments : !startswith(e, "agent-")],
        [for r in local.pipeline_access[p].repositories : contains(["platform", "gwcfg"], r)],
      ]
    ]))
    error_message = "Platform-project pipelines, lab-up and lab-down included, use no agent connection, environment or repository (ADR-047)."
  }

  assert {
    condition     = alltrue([for k, a in local.pipeline_access : alltrue([for c in a.connections : startswith(c, "agent-sta-")]) if startswith(k, "agent-staff-assistant-")])
    error_message = "The workload's pipelines use only the workload's own connections."
  }
}

run "agent_objects_live_in_the_workload_project" {
  command = plan

  assert {
    condition     = azuredevops_project.workload["sta"].name == "agent-sta" && length(azuredevops_project.workload) == 1
    error_message = "The first workload's project is agent-sta."
  }

  assert {
    condition = (
      azuredevops_git_repository.this["agent-sta"].project_id == "00000000-0000-0000-0000-00000000d001" &&
      azuredevops_git_repository.this["platform"].project_id == "00000000-0000-0000-0000-00000000d000" &&
      azuredevops_git_repository.this["gwcfg"].project_id == "00000000-0000-0000-0000-00000000d000"
    )
    error_message = "agent-staff-assistant lives in agent-sta; aiplz-platform and aiplz-gateway-config in ai-platform."
  }

  assert {
    condition = alltrue(concat(
      [for k, sc in azuredevops_serviceendpoint_azurerm.pipeline : sc.project_id == (startswith(k, "agent-sta-") ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, e in azuredevops_environment.this : e.project_id == (startswith(k, "agent-sta-") ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, d in azuredevops_build_definition.pipeline : d.project_id == (startswith(k, "agent-staff-assistant-") ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, c in azuredevops_check_approval.prod : c.project_id == (k == "agent-sta" ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, c in azuredevops_check_branch_control.prod_apply : c.project_id == (startswith(k, "agent-sta-") ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, g in azuredevops_variable_group.common : g.project_id == (k == "sta" ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, g in azuredevops_variable_group.environment : g.project_id == (startswith(k, "sta-") ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, a in azuredevops_pipeline_authorization.endpoint : a.project_id == (startswith(k, "agent-staff-assistant-") ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, a in azuredevops_pipeline_authorization.environment : a.project_id == (startswith(k, "agent-staff-assistant-") ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, a in azuredevops_pipeline_authorization.variable_group : a.project_id == (startswith(k, "agent-staff-assistant-") ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, a in azuredevops_pipeline_authorization.queue : a.project_id == (startswith(k, "agent-staff-assistant-") ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, p in azuredevops_git_permissions.persona : p.project_id == (k == "security/agent-sta" ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
      [for k, p in azuredevops_build_definition_permissions.persona : p.project_id == (strcontains(k, "/agent-staff-assistant-") ? "00000000-0000-0000-0000-00000000d001" : "00000000-0000-0000-0000-00000000d000")],
    ))
    error_message = "Every agent Azure DevOps object is in agent-sta, every other one in ai-platform."
  }

  assert {
    condition = alltrue([
      for kind in ["ci", "cd", "up", "down"] : (
        azuredevops_pipeline_authorization.repository["agent-staff-assistant-${kind}/platform"].project_id == "00000000-0000-0000-0000-00000000d000" &&
        azuredevops_pipeline_authorization.repository["agent-staff-assistant-${kind}/platform"].pipeline_project_id == "00000000-0000-0000-0000-00000000d001"
      )
    ])
    error_message = "Every workload pipeline is authorised on aiplz-platform in the platform project, with pipeline_project_id = the workload project."
  }

  assert {
    condition     = alltrue([for k, a in azuredevops_pipeline_authorization.repository : a.pipeline_project_id == null if !startswith(k, "agent-")])
    error_message = "Same-project repository authorisations keep pipeline_project_id unset (no change to the platform's grants)."
  }

  # Every project the bootstrap owns, the platform's included, gets the same strict pipeline settings (ADR-047).
  assert {
    condition = (
      toset(keys(azuredevops_project_pipeline_settings.this)) == toset(["platform", "sta"]) &&
      alltrue([
        for k, s in azuredevops_project_pipeline_settings.this : (
          s.project_id == local.project_ids[k] &&
          s.enforce_job_scope &&
          s.enforce_job_scope_for_release &&
          s.enforce_referenced_repo_scoped_token &&
          s.enforce_settable_var &&
          !s.publish_pipeline_metadata &&
          s.status_badges_are_private
        )
      ])
    )
    error_message = "Every project (ai-platform and agent-sta) runs its pipelines with the job scope limited to it and to referenced repositories, no settable variables, and no public metadata or badges."
  }

  assert {
    condition = (
      data.azuredevops_identity_user.workload_build_service["sta"].name == "agent-sta Build Service (contoso-test)" &&
      length(azuredevops_group_membership.workload_build_service_platform_readers["sta"].members) == 1 &&
      azuredevops_group_membership.workload_build_service_platform_readers["sta"].mode == "add"
    )
    error_message = "The workload project's build identity (looked up once the project exists) joins the platform project's Readers."
  }

  assert {
    condition = (
      local.prod_approvers["agent-sta"] == ["agent_sta_developers", "platform_engineers"] &&
      strcontains(azuredevops_check_approval.prod["agent-sta"].instructions, "Approvers: grp-agent-sta-devs + grp-aiplz-platform-engineers.")
    )
    error_message = "The workload's prod approvers are its developers and the platform engineers."
  }
}

# A team vended into a running lab: its repository starts empty while the others are protected.
run "workload_branch_policies_follow_their_own_switch" {
  command = plan

  variables {
    enable_branch_policies = true
    agent_workloads = {
      sta = {
        repository_name            = "agent-staff-assistant"
        developers_group_object_id = "00000000-0000-0000-0000-0000000000a3"
        branch_policies            = false
      }
    }
  }

  assert {
    condition = (
      toset(keys(azuredevops_branch_policy_min_reviewers.main)) == toset(["platform", "gwcfg"]) &&
      toset(keys(azuredevops_branch_policy_build_validation.main)) == toset(["platform", "gwcfg"]) &&
      toset(keys(azuredevops_branch_policy_auto_reviewers.owner)) == toset(["platform", "gwcfg"])
    )
    error_message = "A workload with branch_policies = false gets none (its new repository is still empty); the platform's stay."
  }

  assert {
    condition = (
      azuredevops_check_branch_control.prod_apply["platform-apply-prod"].verify_branch_protection &&
      !azuredevops_check_branch_control.prod_apply["agent-sta-apply-prod"].verify_branch_protection
    )
    error_message = "Branch control verifies protection only where branch policies exist."
  }
}

run "a_second_workload_is_one_map_entry" {
  command = plan

  variables {
    agent_workloads = {
      sta = {
        repository_name            = "agent-staff-assistant"
        developers_group_object_id = "00000000-0000-0000-0000-0000000000a3"
      }
      wrt = {
        repository_name            = "agent-ward-rota"
        developers_group_object_id = "00000000-0000-0000-0000-0000000000a6"
      }
    }
  }

  override_resource {
    target          = azuredevops_project.workload["wrt"]
    override_during = plan
    values          = { id = "00000000-0000-0000-0000-00000000d002" }
  }

  assert {
    condition     = toset([for p in azuredevops_project.workload : p.name]) == toset(["agent-sta", "agent-wrt"])
    error_message = "Each workload gets its own project."
  }

  assert {
    condition = (
      toset(keys(azuredevops_project_pipeline_settings.this)) == toset(["platform", "sta", "wrt"]) &&
      azuredevops_project_pipeline_settings.this["wrt"].project_id == "00000000-0000-0000-0000-00000000d002" &&
      alltrue([for s in azuredevops_project_pipeline_settings.this : s.enforce_job_scope && s.enforce_referenced_repo_scoped_token && s.enforce_settable_var])
    )
    error_message = "The second workload's project gets the same strict pipeline settings as every other project."
  }

  assert {
    condition = (
      toset([for k, d in azuredevops_build_definition.pipeline : k if d.project_id == "00000000-0000-0000-0000-00000000d002"]) ==
      toset(["agent-ward-rota-ci", "agent-ward-rota-cd", "agent-ward-rota-up", "agent-ward-rota-down"])
    )
    error_message = "The second workload's four pipelines live in its own project."
  }

  assert {
    condition = (
      contains([for rg in azurerm_resource_group.this : rg.name], "rg-agent-wrt-dev-eus2") &&
      azurerm_container_registry.agent["wrt"].name == "cragentwrt${output.name_suffix}" &&
      azurerm_storage_container.state["agent-wrt"].name == "tfstate-agent-wrt" &&
      contains([for i in azurerm_user_assigned_identity.pipeline : i.name], "id-agent-wrt-apply-prod") &&
      contains([for sc in azuredevops_serviceendpoint_azurerm.pipeline : sc.service_endpoint_name], "sc-agent-ward-rota-prod-apply")
    )
    error_message = "The second workload gets its resource groups, registry, state container, identities and connections from the naming module."
  }

  # No change to platform objects: the same grants, variables and memberships as with one workload.
  assert {
    condition = (
      toset([for k, a in local.endpoint_authorizations : k if !startswith(a.pipeline, "agent-")]) == toset(flatten([
        [for c in ["platform-plan-dev", "platform-plan-prod"] : "aiplz-platform-ci/${c}"],
        [for c in ["platform-plan-dev", "platform-plan-prod", "platform-apply-dev", "platform-apply-prod"] : "aiplz-platform-cd/${c}"],
        [for r in ["platform", "gwcfg"] : [for role in ["plan", "apply"] : [for e in ["dev", "prod"] : "lab-up/${r}-${role}-${e}"]]],
        [for r in ["platform", "gwcfg"] : [for e in ["dev", "prod"] : "lab-down/${r}-apply-${e}"]],
        [for c in ["gwcfg-plan-dev", "gwcfg-plan-prod"] : "aiplz-gateway-config-ci/${c}"],
        [for c in ["gwcfg-plan-dev", "gwcfg-plan-prod", "gwcfg-apply-dev", "gwcfg-apply-prod"] : "aiplz-gateway-config-cd/${c}"],
      ]))
    )
    error_message = "A second workload must not change the platform pipelines' connections."
  }

  assert {
    condition = (
      toset([for v in azuredevops_variable_group.environment["platform-dev"].variable : v.name]) == toset(concat(
        ["ENVIRONMENT", "GWCFG_APPLY_PRINCIPAL_ID"],
        flatten([for n in ["PLATFORM_PLAN", "PLATFORM_APPLY", "GWCFG_PLAN", "GWCFG_APPLY"] : ["${n}_SERVICE_CONNECTION_ID", "${n}_CLIENT_ID"]]),
      )) &&
      toset(keys(azuredevops_group_membership.workload_developers_platform_readers)) == toset(["sta", "wrt"]) &&
      toset([for k, a in local.repository_authorizations : k if !startswith(a.pipeline, "agent-")]) == toset([
        "lab-up/platform", "lab-up/gwcfg", "lab-down/platform", "lab-down/gwcfg", "aiplz-gateway-config-ci/platform", "aiplz-gateway-config-cd/platform",
      ]) &&
      length([for k in keys(azurerm_role_assignment.pipeline) : k if(startswith(k, "platform-") || startswith(k, "gwcfg-")) && !strcontains(k, "/agent-")]) == 40 &&
      toset([for k in keys(azurerm_role_assignment.pipeline) : k if startswith(k, "gwcfg-") && strcontains(k, "/agent-")]) == toset([
        for t in setproduct(["sta", "wrt"], ["dev", "prod"]) : "gwcfg-apply-${t[1]}/rbac-admin/agent-${t[0]}-${t[1]}"
      ]) &&
      length(azurerm_role_assignment.gateway_key_writer) == 4 && length(azurerm_role_assignment.deleted_key_vault_reader) == 4
    )
    error_message = "A second workload must not change the platform variable groups, the platform repository grants or the platform and gateway-config roles, beyond gateway-config's gateway-key rights on its resource groups (ADR-053; its team joins the platform Readers through its own membership)."
  }

  assert {
    condition = (
      azuredevops_git_permissions.persona["agent_wrt_developers/gwcfg"].project_id == "00000000-0000-0000-0000-00000000d000" &&
      azuredevops_pipeline_authorization.repository["agent-ward-rota-up/platform"].pipeline_project_id == "00000000-0000-0000-0000-00000000d002"
    )
    error_message = "The second team opens onboarding pull requests in the platform project and reads aiplz-platform from its own."
  }
}

run "no_agent_workload_is_allowed" {
  command = plan

  variables {
    agent_workloads = {}
  }

  assert {
    condition     = length(azuredevops_project.workload) == 0 && length(azuredevops_build_definition.pipeline) == 6 && length(azurerm_user_assigned_identity.pipeline) == 8
    error_message = "Without agent workloads the bootstrap vends the platform project only."
  }

  assert {
    condition     = keys(azuredevops_project_pipeline_settings.this) == ["platform"]
    error_message = "The platform project gets its strict pipeline settings without any agent workload."
  }
}
