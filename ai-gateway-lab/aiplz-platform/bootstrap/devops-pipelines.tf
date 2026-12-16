# The YAML pipelines of data.py PIPELINES, keyed by name (unique across projects). The platform project runs
# aiplz-platform-ci/-cd, lab-up, lab-down and aiplz-gateway-config-ci/-cd; each agent project runs its repository's
# <repo>-ci, -cd, -up and -down (ADR-047). Each YAML file lives in its own repository under pipelines/; its triggers
# are in the YAML (ci_trigger use_yaml). Azure Repos ignores YAML `pr:` triggers: CI runs through the
# build-validation branch policy (devops-branch-policies.tf).

locals {
  pipelines = merge(
    {
      "aiplz-platform-ci"       = { repository = "platform" }
      "aiplz-platform-cd"       = { repository = "platform" }
      "lab-up"                  = { repository = "platform" }
      "lab-down"                = { repository = "platform" }
      "aiplz-gateway-config-ci" = { repository = "gwcfg" }
      "aiplz-gateway-config-cd" = { repository = "gwcfg" }
    },
    merge([
      for wl in values(local.workloads) : {
        for kind in ["ci", "cd", "up", "down"] : "${wl.repository_name}-${kind}" => { repository = wl.repository_key }
      }
    ]...),
  )

  ci_pipelines = { for repo, r in local.repositories : repo => "${r.name}-ci" }
}

resource "azuredevops_build_definition" "pipeline" {
  for_each = local.pipelines

  project_id = local.project_ids[local.repositories[each.value.repository].project]
  name       = each.key
  path       = "\\${local.repositories[each.value.repository].name}"

  ci_trigger {
    use_yaml = true
  }

  # Azure DevOps accepts the definition while the repository is still empty (the YAML arrives with the first push,
  # guide step 2.4), but a push to a definition created before its YAML starts no run: each CD runs by hand once
  # (README). branch_name keeps its refs/heads/ prefix: without it a pipeline resource trigger from another project
  # does not fire (Learn, "Configure pipeline triggers").
  repository {
    repo_type   = "TfsGit"
    repo_id     = azuredevops_git_repository.this[each.value.repository].id
    branch_name = "refs/heads/main"
    yml_path    = "pipelines/${each.key}.yml"
  }
}
