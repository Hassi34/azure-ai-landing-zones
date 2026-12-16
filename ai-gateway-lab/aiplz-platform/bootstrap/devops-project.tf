# The Azure DevOps projects and the groups inside them (ADR-002, ADR-047): the platform team's project
# (aiplz-platform, aiplz-gateway-config, lab-up, lab-down) and one project per agent workload, vended from agent_workloads.
# Pipelines, connections and environments are in the devops-*.tf files next to this one; what an agent project's
# pipelines may read in the platform project is in devops-cross-project.tf.

resource "azuredevops_project" "lab" {
  name               = var.azure_devops_project_name
  description        = "AI gateway lab, platform team: the private AI gateway (APIM), Foundry and the hub network (aiplz-platform), the gateway configuration (aiplz-gateway-config), lab-up and lab-down. Each agent workload has its own project. Managed by aiplz-platform/bootstrap."
  visibility         = "private"
  version_control    = "Git"
  work_item_template = "Agile"

  features = {
    boards       = "enabled"
    repositories = "enabled"
    pipelines    = "enabled"
    testplans    = "disabled"
    artifacts    = "disabled"
  }
}

# One project per agent workload (workload vending, ADR-047, ADR-052): its repository, pipelines, service connections, environments and
# variable groups, so its pipelines, approvals and connections are separate from the platform's and from every other
# team's. Deleting a project deletes the team's repository and run history: Terraform refuses to (offboarding removes
# this block on purpose, as full teardown does for the state account).
resource "azuredevops_project" "workload" {
  for_each = local.workloads

  name               = each.value.project_name
  description        = "Agent team ${local.persona_group_names[each.value.developers_group]}: ${each.value.repository_name}, its pipelines, service connections, environments and variable groups. Vended by aiplz-platform/bootstrap (ADR-047)."
  visibility         = "private"
  version_control    = "Git"
  work_item_template = "Agile"

  features = {
    boards       = "enabled"
    repositories = "enabled"
    pipelines    = "enabled"
    testplans    = "disabled"
    artifacts    = "disabled"
  }

  lifecycle {
    prevent_destroy = true
  }
}

# Pipeline settings of every project, the platform's and each agent workload's, at their most restrictive: job tokens
# scoped to the project and to the repositories a job references, no queue-time variables, no public metadata or
# badges. The pipelines are written for exactly this (cross-project reads go through devops-cross-project.tf).
# verify on the first deployment: the PAT scopes of the README suffice for this API; if the provider refuses, the
# README's fallback is a one-day Full access token, revoked right after the apply.
resource "azuredevops_project_pipeline_settings" "this" {
  for_each = local.projects

  project_id = local.project_ids[each.key]

  enforce_job_scope                    = true
  enforce_job_scope_for_release        = true
  enforce_referenced_repo_scoped_token = true
  enforce_settable_var                 = true
  publish_pipeline_metadata            = false
  status_badges_are_private            = true
}

# The persona Entra groups that work in Azure DevOps, materialised in the organisation by their object IDs (FinOps
# has no Azure DevOps access). `group_id` of these resources is the Azure DevOps identity ID that approvals and
# required-reviewer policies take; `descriptor` is what memberships and permissions take.
resource "azuredevops_group" "persona" {
  for_each = { for k, v in var.persona_group_object_ids : k => v if k != "finops" }

  origin_id = each.value
}

# Each agent workload's developers group (grp-agent-<code>-devs), materialised the same way.
resource "azuredevops_group" "workload_developers" {
  for_each = local.workloads

  origin_id = each.value.developers_group_object_id
}

locals {
  # Every materialised group by its persona_group_names key: platform personas and agent_<code>_developers.
  ado_groups = merge(
    azuredevops_group.persona,
    { for code, g in azuredevops_group.workload_developers : local.workloads[code].developers_group => g },
  )
}

# Contributors and Readers of every project, key "<project>/<group>" (project = platform or a workload code).
data "azuredevops_group" "project" {
  for_each = {
    for t in setproduct(keys(local.projects), ["Contributors", "Readers"]) : "${t[0]}/${t[1]}" => { project = t[0], name = t[1] }
  }

  project_id = local.project_ids[each.value.project]
  name       = each.value.name
}

# ---------------------------------------------------------------------------------------------- platform project
# Platform engineers run the platform and the lab: project Contributors. Everyone else reads the project and gets
# repository and pipeline rights below (devops-permissions.tf).
resource "azuredevops_group_membership" "contributors" {
  group   = data.azuredevops_group.project["platform/Contributors"].descriptor
  members = [azuredevops_group.persona["platform_engineers"].descriptor]
  mode    = "add"
}

resource "azuredevops_group_membership" "readers" {
  group = data.azuredevops_group.project["platform/Readers"].descriptor
  members = [
    azuredevops_group.persona["gateway_operators"].descriptor,
    azuredevops_group.persona["security"].descriptor,
  ]
  mode = "add"
}

# Agent teams are Readers of the platform project: they open their onboarding pull requests in aiplz-gateway-config
# (devops-permissions.tf). One membership per workload, so adding a workload leaves the platform's own membership untouched.
resource "azuredevops_group_membership" "workload_developers_platform_readers" {
  for_each = local.workloads

  group   = data.azuredevops_group.project["platform/Readers"].descriptor
  members = [azuredevops_group.workload_developers[each.key].descriptor]
  mode    = "add"
}

# ---------------------------------------------------------------------------------------------- agent projects
# The team owns its project: Contributors. Platform engineers and Security read it (they approve prod deployments
# and review pull requests, devops-environments-and-checks.tf and devops-permissions.tf).
resource "azuredevops_group_membership" "workload_contributors" {
  for_each = local.workloads

  group   = data.azuredevops_group.project["${each.key}/Contributors"].descriptor
  members = [azuredevops_group.workload_developers[each.key].descriptor]
  mode    = "add"
}

resource "azuredevops_group_membership" "workload_readers" {
  for_each = local.workloads

  group = data.azuredevops_group.project["${each.key}/Readers"].descriptor
  members = [
    azuredevops_group.persona["platform_engineers"].descriptor,
    azuredevops_group.persona["security"].descriptor,
  ]
  mode = "add"
}
