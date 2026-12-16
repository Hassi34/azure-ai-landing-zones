# Pipelines for the platform layers (platform ADR-0113–0119): variable groups, pipeline definitions,
# explicit authorizations and — once the branches exist — branch policies.

locals {
  # Pipeline definitions in zava-platform; `targets` are the layer environments each one runs.
  pipelines = {
    "zava-platform-ci" = { yaml = "pipelines/ci.yml", targets = [], applies = false }
    "identity"         = { yaml = "pipelines/identity.yml", targets = ["identity-prod"], applies = true }
    "platform"         = { yaml = "pipelines/platform.yml", targets = ["platform-canary", "platform-prod"], applies = true }
    "vending"          = { yaml = "pipelines/vending.yml", targets = ["vending-canary", "vending-prod"], applies = true }
    "drift"            = { yaml = "pipelines/drift.yml", targets = keys(local.layer_environments), applies = false }
  }

  pipeline_endpoint_authorizations = merge([
    for p, cfg in local.pipelines : {
      for pair in setproduct(cfg.targets, cfg.applies ? ["plan", "apply"] : ["plan"]) :
      "${p}/${pair[0]}-${pair[1]}" => { pipeline = p, identity = "${pair[0]}-${pair[1]}" }
    }
  ]...)

  pipeline_target_authorizations = merge([
    for p, cfg in local.pipelines : { for t in cfg.targets : "${p}/${t}" => { pipeline = p, target = t, applies = cfg.applies } }
  ]...)

  platform_repository_id = azuredevops_git_repository.this["zava-platform"].id
}

# One variable group per layer environment; the names are the contract the pipeline templates read
# (shared with subscription vending). No secrets.
resource "azuredevops_variable_group" "layer" {
  for_each = local.layer_environments

  project_id   = azuredevops_project.this.id
  name         = "vg-${each.key}"
  description  = "Terraform settings for the ${each.value.layer} layer (${each.value.environment}). Managed by zava-platform/bootstrap."
  allow_access = false

  dynamic "variable" {
    for_each = {
      BACKEND_TENANT_ID            = var.tenant_id
      BACKEND_SUBSCRIPTION_ID      = var.subscription_ids.platform
      BACKEND_RESOURCE_GROUP_NAME  = azurerm_resource_group.state[each.value.layer].name
      BACKEND_STORAGE_ACCOUNT_NAME = module.state_storage[each.value.layer].name
      BACKEND_CONTAINER_NAME       = each.value.environment
      BACKEND_USE_AZUREAD_AUTH     = "true"
      ARM_TENANT_ID                = var.tenant_id
      ARM_SUBSCRIPTION_ID          = var.subscription_ids.platform
      PLAN_CLIENT_ID               = module.identity["${each.key}-plan"].client_id
      APPLY_CLIENT_ID              = module.identity["${each.key}-apply"].client_id
      PLAN_SERVICE_CONNECTION      = azuredevops_serviceendpoint_azurerm.layer["${each.key}-plan"].service_endpoint_name
      APPLY_SERVICE_CONNECTION     = azuredevops_serviceendpoint_azurerm.layer["${each.key}-apply"].service_endpoint_name
      PLAN_SERVICE_CONNECTION_ID   = azuredevops_serviceendpoint_azurerm.layer["${each.key}-plan"].id
      APPLY_SERVICE_CONNECTION_ID  = azuredevops_serviceendpoint_azurerm.layer["${each.key}-apply"].id
      AZDO_ENVIRONMENT             = azuredevops_environment.layer[each.key].name
    }
    content {
      name  = variable.key
      value = variable.value
    }
  }
}

resource "azuredevops_build_definition" "platform" {
  for_each = local.pipelines

  project_id = azuredevops_project.this.id
  name       = each.key
  path       = "\\zava-platform"

  ci_trigger {
    use_yaml = true
  }

  repository {
    repo_type   = "TfsGit"
    repo_id     = local.platform_repository_id
    branch_name = "refs/heads/main"
    yml_path    = each.value.yaml
  }
}

data "azuredevops_agent_queue" "pool" {
  project_id = azuredevops_project.this.id
  name       = module.managed_devops_pool.name

  depends_on = [module.managed_devops_pool]
}

resource "azuredevops_pipeline_authorization" "queue" {
  for_each = local.pipelines

  project_id  = azuredevops_project.this.id
  resource_id = data.azuredevops_agent_queue.pool.id
  type        = "queue"
  pipeline_id = azuredevops_build_definition.platform[each.key].id
}

# Each pipeline may use exactly its service connections: plan always, apply only where it applies.
resource "azuredevops_pipeline_authorization" "endpoint" {
  for_each = local.pipeline_endpoint_authorizations

  project_id  = azuredevops_project.this.id
  resource_id = azuredevops_serviceendpoint_azurerm.layer[each.value.identity].id
  type        = "endpoint"
  pipeline_id = azuredevops_build_definition.platform[each.value.pipeline].id
}

resource "azuredevops_pipeline_authorization" "variable_group" {
  for_each = local.pipeline_target_authorizations

  project_id  = azuredevops_project.this.id
  resource_id = azuredevops_variable_group.layer[each.value.target].id
  type        = "variablegroup"
  pipeline_id = azuredevops_build_definition.platform[each.value.pipeline].id
}

resource "azuredevops_pipeline_authorization" "environment" {
  for_each = { for k, v in local.pipeline_target_authorizations : k => v if v.applies }

  project_id  = azuredevops_project.this.id
  resource_id = azuredevops_environment.layer[each.value.target].id
  type        = "environment"
  pipeline_id = azuredevops_build_definition.platform[each.value.pipeline].id
}

# Branch policies need the branches to exist: set enable_branch_policies = true after the first push
# of main and develop (README). One reviewer, and the submitter may approve (single-person lab).
locals {
  protected_branches = var.enable_branch_policies ? toset(["refs/heads/main", "refs/heads/develop"]) : toset([])

  build_validations = {
    for pair in setproduct(local.protected_branches, ["zava-platform-ci", "identity", "platform", "vending"]) :
    "${pair[0]}/${pair[1]}" => { branch = pair[0], pipeline = pair[1] }
  }

  build_validation_paths = {
    "zava-platform-ci" = null
    "identity"         = ["/identity/*", "/pipelines/*", "!/identity/assignments/*"]
    "platform"         = ["/platform/*", "/modules/*", "/pipelines/*"]
    "vending"          = ["/vending/*", "/modules/*", "/pipelines/*"]
  }
}

resource "azuredevops_branch_policy_build_validation" "platform" {
  for_each = local.build_validations

  project_id = azuredevops_project.this.id
  enabled    = true
  blocking   = true

  settings {
    display_name        = "${each.value.pipeline} validation"
    build_definition_id = azuredevops_build_definition.platform[each.value.pipeline].id
    valid_duration      = 720
    filename_patterns   = local.build_validation_paths[each.value.pipeline]

    scope {
      repository_id  = local.platform_repository_id
      repository_ref = each.value.branch
      match_type     = "Exact"
    }
  }
}

resource "azuredevops_branch_policy_min_reviewers" "platform" {
  for_each = local.protected_branches

  project_id = azuredevops_project.this.id
  enabled    = true
  blocking   = true

  settings {
    reviewer_count     = 1
    submitter_can_vote = true

    scope {
      repository_id  = local.platform_repository_id
      repository_ref = each.key
      match_type     = "Exact"
    }
  }
}
