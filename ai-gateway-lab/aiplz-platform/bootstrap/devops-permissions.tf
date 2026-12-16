# Repository and pipeline rights of the persona groups (data.py PERSONAS), in each repository's project (ADR-047).
# Platform engineers are Contributors of the platform project, each agent workload's team of its own (devops-project.tf), which
# gives them their repositories; the others are Readers plus exactly what their persona does. Permissions merge with
# the inherited ones (replace = false).

locals {
  contribute = {
    GenericRead           = "Allow"
    GenericContribute     = "Allow"
    CreateBranch          = "Allow"
    CreateTag             = "Allow"
    PullRequestContribute = "Allow"
  }

  git_permissions = merge(
    {
      # Owners of their repository (Readers of the platform project).
      "gateway_operators/gwcfg" = { group = "gateway_operators", repository = "gwcfg", permissions = local.contribute }
      # Security reviews and votes everywhere but writes nowhere.
      "security/platform" = { group = "security", repository = "platform", permissions = { GenericRead = "Allow", PullRequestContribute = "Allow" } }
      "security/gwcfg"    = { group = "security", repository = "gwcfg", permissions = { GenericRead = "Allow", PullRequestContribute = "Allow" } }
    },
    merge([
      for wl in values(local.workloads) : {
        # Workload teams ask for gateway access by pull request to aiplz-gateway-config/onboarding (main stays protected by
        # the policies: Gateway operators and Security must approve).
        "${wl.developers_group}/gwcfg" = {
          group = wl.developers_group, repository = "gwcfg"
          permissions = {
            GenericRead           = "Allow"
            GenericContribute     = "Allow"
            CreateBranch          = "Allow"
            PullRequestContribute = "Allow"
          }
        }
        # Security reads and votes in the team's repository too.
        "security/${wl.repository_key}" = {
          group = "security", repository = wl.repository_key, permissions = { GenericRead = "Allow", PullRequestContribute = "Allow" }
        }
      }
    ]...),
  )

  # Owners queue and stop their own pipelines (Readers can only view them; a workload's team is Contributor of its
  # project, and the grant keeps that explicit whatever the project's defaults become).
  build_permissions = merge(
    { for p, v in local.pipelines : "gateway_operators/${p}" => { group = "gateway_operators", pipeline = p } if v.repository == "gwcfg" },
    merge([
      for wl in values(local.workloads) : {
        for p, v in local.pipelines : "${wl.developers_group}/${p}" => { group = wl.developers_group, pipeline = p } if v.repository == wl.repository_key
      }
    ]...),
  )
}

resource "azuredevops_git_permissions" "persona" {
  for_each = local.git_permissions

  project_id    = local.project_ids[local.repositories[each.value.repository].project]
  repository_id = azuredevops_git_repository.this[each.value.repository].id
  principal     = local.ado_groups[each.value.group].descriptor
  permissions   = each.value.permissions
  replace       = false
}

resource "azuredevops_build_definition_permissions" "persona" {
  for_each = local.build_permissions

  project_id          = local.project_ids[local.pipeline_projects[each.value.pipeline]]
  build_definition_id = azuredevops_build_definition.pipeline[each.value.pipeline].id
  principal           = local.ado_groups[each.value.group].descriptor
  replace             = false

  permissions = {
    ViewBuilds          = "Allow"
    ViewBuildDefinition = "Allow"
    QueueBuilds         = "Allow"
    StopBuilds          = "Allow"
  }
}
