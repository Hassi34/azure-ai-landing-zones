# Each pipeline may use exactly the service connections, environments, variable groups and repositories it needs
# (no "grant access to all pipelines"). lab-up and lab-down act on the platform and gateway-config for an environment
# chosen at run time; each agent workload's -up and -down do the same for its landing zone, in its own project (ADR-047).
# Keys stay <pipeline>/<connection|environment|repository|common|dev|prod> whatever project a pipeline lives in:
# Terraform creates and destroys two instances that stand for the same real grant in no fixed order, so a renamed key
# could revoke a grant that is still needed.

locals {
  connections_of = {
    for repo in keys(local.repositories) : repo => {
      plan  = [for env in local.environments : "${repo}-plan-${env}"]
      apply = [for env in local.environments : "${repo}-apply-${env}"]
    }
  }

  pipeline_access = merge(
    {
      "aiplz-platform-ci" = {
        connections  = local.connections_of.platform.plan
        environments = []
        repositories = []
      }
      "aiplz-platform-cd" = {
        connections  = concat(local.connections_of.platform.plan, local.connections_of.platform.apply)
        environments = ["platform-dev", "platform-prod"]
        repositories = []
      }
      # Plans with the plan identities, applies in deployment jobs on the four environments, ends with T2 + T9.
      # The agent workloads come up in their own projects: their <repo>-up triggers on this run's lab_prove_<env>.
      "lab-up" = {
        connections  = concat(local.connections_of.platform.plan, local.connections_of.platform.apply, local.connections_of.gwcfg.plan, local.connections_of.gwcfg.apply)
        environments = ["platform-dev", "platform-prod", "gwcfg-dev", "gwcfg-prod"]
        repositories = ["platform", "gwcfg"]
      }
      # Plain teardown jobs with the apply identities only: no environment, so no approval (ADR-028).
      "lab-down" = {
        connections  = concat(local.connections_of.platform.apply, local.connections_of.gwcfg.apply)
        environments = []
        repositories = ["platform", "gwcfg"]
      }
      "aiplz-gateway-config-ci" = {
        connections  = local.connections_of.gwcfg.plan
        environments = []
        repositories = ["platform"]
      }
      "aiplz-gateway-config-cd" = {
        connections  = concat(local.connections_of.gwcfg.plan, local.connections_of.gwcfg.apply)
        environments = ["gwcfg-dev", "gwcfg-prod"]
        repositories = ["platform"]
      }
    },
    # Every agent pipeline reads aiplz-platform (templates, scripts, module sources) across projects.
    merge([
      for wl in values(local.workloads) : {
        "${wl.repository_name}-ci" = {
          connections  = local.connections_of[wl.repository_key].plan
          environments = []
          repositories = ["platform"]
        }
        # The build pushes with the dev apply identity (AcrPush); smoke tests and tag moves use each env's apply identity.
        "${wl.repository_name}-cd" = {
          connections  = concat(local.connections_of[wl.repository_key].plan, local.connections_of[wl.repository_key].apply)
          environments = ["${wl.repository_key}-dev", "${wl.repository_key}-prod"]
          repositories = ["platform"]
        }
        # lab-up's part for this workload: images behind env-<env>, landing zone + agents, smoke tests (prod waits for approval).
        "${wl.repository_name}-up" = {
          connections  = concat(local.connections_of[wl.repository_key].plan, local.connections_of[wl.repository_key].apply)
          environments = ["${wl.repository_key}-dev", "${wl.repository_key}-prod"]
          repositories = ["platform"]
        }
        # lab-down's part: runtime off in plain jobs, apply identities only, no environment (ADR-028).
        "${wl.repository_name}-down" = {
          connections  = local.connections_of[wl.repository_key].apply
          environments = []
          repositories = ["platform"]
        }
      }
    ]...),
  )

  endpoint_authorizations = merge([
    for p, a in local.pipeline_access : { for c in a.connections : "${p}/${c}" => { pipeline = p, connection = c } }
  ]...)
  environment_authorizations = merge([
    for p, a in local.pipeline_access : { for e in a.environments : "${p}/${e}" => { pipeline = p, environment = e } }
  ]...)
  repository_authorizations = merge([
    for p, a in local.pipeline_access : { for r in a.repositories : "${p}/${r}" => { pipeline = p, repository = r } }
  ]...)
  variable_group_authorizations = merge([
    for p in keys(local.pipelines) : merge(
      { "${p}/common" = { pipeline = p, group = "common" } },
      { for env in local.environments : "${p}/${env}" => { pipeline = p, group = env } },
    )
  ]...)

  # The project each pipeline lives in (a key of local.projects).
  pipeline_projects = { for p, v in local.pipelines : p => local.repositories[v.repository].project }
}

resource "azuredevops_pipeline_authorization" "endpoint" {
  for_each = local.endpoint_authorizations

  project_id  = local.project_ids[local.pipeline_projects[each.value.pipeline]]
  type        = "endpoint"
  resource_id = azuredevops_serviceendpoint_azurerm.pipeline[each.value.connection].id
  pipeline_id = azuredevops_build_definition.pipeline[each.value.pipeline].id

  lifecycle {
    precondition {
      condition     = local.pipeline_identities[each.value.connection].project == local.pipeline_projects[each.value.pipeline]
      error_message = "${each.value.pipeline} may only use service connections of its own project."
    }
  }
}

resource "azuredevops_pipeline_authorization" "environment" {
  for_each = local.environment_authorizations

  project_id  = local.project_ids[local.pipeline_projects[each.value.pipeline]]
  type        = "environment"
  resource_id = azuredevops_environment.this[each.value.environment].id
  pipeline_id = azuredevops_build_definition.pipeline[each.value.pipeline].id

  lifecycle {
    precondition {
      condition     = local.ado_environments[each.value.environment].project == local.pipeline_projects[each.value.pipeline]
      error_message = "${each.value.pipeline} may only deploy to environments of its own project."
    }
  }
}

# Repository resources (templates @platform, checkouts @gwcfg), needed because "Protect access to repositories in YAML
# pipelines" is on in every project (devops-project.tf). The authorisation lives in the repository's project; for an
# agent pipeline reading aiplz-platform, pipeline_project_id names the agent project (null = the same project, the
# provider's default). The provider prefixes the project ID to the repository ID itself.
resource "azuredevops_pipeline_authorization" "repository" {
  for_each = local.repository_authorizations

  project_id          = local.project_ids[local.repositories[each.value.repository].project]
  type                = "repository"
  resource_id         = azuredevops_git_repository.this[each.value.repository].id
  pipeline_id         = azuredevops_build_definition.pipeline[each.value.pipeline].id
  pipeline_project_id = local.repositories[each.value.repository].project == local.pipeline_projects[each.value.pipeline] ? null : local.project_ids[local.pipeline_projects[each.value.pipeline]]
}

resource "azuredevops_pipeline_authorization" "variable_group" {
  for_each = local.variable_group_authorizations

  project_id  = local.project_ids[local.pipeline_projects[each.value.pipeline]]
  type        = "variablegroup"
  resource_id = each.value.group == "common" ? azuredevops_variable_group.common[local.pipeline_projects[each.value.pipeline]].id : azuredevops_variable_group.environment["${local.pipeline_projects[each.value.pipeline]}-${each.value.group}"].id
  pipeline_id = azuredevops_build_definition.pipeline[each.value.pipeline].id
}

# The Microsoft-hosted pool's queue in each project, authorised per pipeline like everything else: no run waits for a
# *Permit*, whether or not the project opened the queue to all pipelines.
data "azuredevops_agent_queue" "hosted" {
  for_each = local.projects

  project_id = local.project_ids[each.key]
  name       = "Azure Pipelines"
}

resource "azuredevops_pipeline_authorization" "queue" {
  for_each = local.pipelines

  project_id  = local.project_ids[local.pipeline_projects[each.key]]
  type        = "queue"
  resource_id = data.azuredevops_agent_queue.hosted[local.pipeline_projects[each.key]].id
  pipeline_id = azuredevops_build_definition.pipeline[each.key].id
}
