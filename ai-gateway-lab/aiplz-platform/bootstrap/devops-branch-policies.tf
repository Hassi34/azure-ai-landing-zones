# Branch policies on main (guide page 09): no direct push, one reviewer (you may approve your own pull request in the
# solo lab), comments resolved, the repository's CI pipeline as build validation, the owning persona as required
# reviewer and Security as required reviewer on network and onboarding paths. Off for the first apply, because a
# policy would refuse the initial push (guide 2.4: apply again with enable_branch_policies = true). An agent workload
# vended into a running lab has its own switch on top (agent_workloads.<code>.branch_policies, ADR-047): its repository
# starts empty while the others are protected. Each policy lives in its repository's project. In aiplz-platform every
# policy also covers the release branches (release/v1, ...): the other repositories' pipelines take the shared templates
# from there, and prod's branch check refuses anything that is not a protected branch (ADR-054).

locals {
  # The repository whose release branches carry the shared pipeline templates, and those branches' prefix (ADR-054).
  template_repository   = "platform"
  release_branch_prefix = "refs/heads/release"

  # Repositories whose effective switch is on (local.repositories[*].branch_policies).
  policy_repositories = { for k, r in local.repositories : k => r if r.branch_policies }

  # Paths Security must review (persona "Security & compliance": network/ and onboarding/). Agent repositories have
  # none: Security reviews a landing zone's network through its landing-zone file in aiplz-gateway-config.
  security_review_paths = {
    platform = [
      "/stacks/network/*",
      "/environments/*/network.tfvars",
      "/modules/network-hub/*",
      "/modules/private-dns/*",
      "/modules/agent-landing-zone/*",
    ]
    gwcfg = ["/onboarding/*"]
  }

  security_review_policies = {
    for repo, paths in local.security_review_paths : repo => paths if local.repositories[repo].branch_policies && length(paths) > 0
  }
}

resource "azuredevops_branch_policy_min_reviewers" "main" {
  for_each = local.policy_repositories

  project_id = local.project_ids[local.repositories[each.key].project]
  enabled    = true
  blocking   = true

  settings {
    reviewer_count                         = 1
    submitter_can_vote                     = true # solo lab; in the hospital the author cannot approve (four-eyes)
    last_pusher_cannot_approve             = false
    allow_completion_with_rejects_or_waits = false
    on_push_reset_approved_votes           = true

    scope {
      repository_id  = azuredevops_git_repository.this[each.key].id
      repository_ref = "refs/heads/main"
      match_type     = "Exact"
    }

    dynamic "scope" {
      for_each = each.key == local.template_repository ? [local.release_branch_prefix] : []
      content {
        repository_id  = azuredevops_git_repository.this[each.key].id
        repository_ref = scope.value
        match_type     = "Prefix"
      }
    }
  }
}

resource "azuredevops_branch_policy_comment_resolution" "main" {
  for_each = local.policy_repositories

  project_id = local.project_ids[local.repositories[each.key].project]
  enabled    = true
  blocking   = true

  settings {
    scope {
      repository_id  = azuredevops_git_repository.this[each.key].id
      repository_ref = "refs/heads/main"
      match_type     = "Exact"
    }

    dynamic "scope" {
      for_each = each.key == local.template_repository ? [local.release_branch_prefix] : []
      content {
        repository_id  = azuredevops_git_repository.this[each.key].id
        repository_ref = scope.value
        match_type     = "Prefix"
      }
    }
  }
}

resource "azuredevops_branch_policy_build_validation" "main" {
  for_each = local.policy_repositories

  project_id = local.project_ids[local.repositories[each.key].project]
  enabled    = true
  blocking   = true

  settings {
    display_name        = "${local.ci_pipelines[each.key]} must pass"
    build_definition_id = azuredevops_build_definition.pipeline[local.ci_pipelines[each.key]].id
    valid_duration      = 720
    manual_queue_only   = false

    scope {
      repository_id  = azuredevops_git_repository.this[each.key].id
      repository_ref = "refs/heads/main"
      match_type     = "Exact"
    }

    dynamic "scope" {
      for_each = each.key == local.template_repository ? [local.release_branch_prefix] : []
      content {
        repository_id  = azuredevops_git_repository.this[each.key].id
        repository_ref = scope.value
        match_type     = "Prefix"
      }
    }
  }
}

# The owning persona reviews every change to its repository. A required-reviewer group with nobody in it blocks
# every pull request: each owning group needs a member before its repository's first pull request.
resource "azuredevops_branch_policy_auto_reviewers" "owner" {
  for_each = local.policy_repositories

  project_id = local.project_ids[local.repositories[each.key].project]
  enabled    = true
  blocking   = true

  settings {
    auto_reviewer_ids  = [local.ado_groups[each.value.owner_group].group_id]
    submitter_can_vote = true
    message            = "${local.persona_group_names[each.value.owner_group]} owns ${each.value.name}."

    scope {
      repository_id  = azuredevops_git_repository.this[each.key].id
      repository_ref = "refs/heads/main"
      match_type     = "Exact"
    }

    dynamic "scope" {
      for_each = each.key == local.template_repository ? [local.release_branch_prefix] : []
      content {
        repository_id  = azuredevops_git_repository.this[each.key].id
        repository_ref = scope.value
        match_type     = "Prefix"
      }
    }
  }
}

resource "azuredevops_branch_policy_auto_reviewers" "security" {
  for_each = local.security_review_policies

  project_id = local.project_ids[local.repositories[each.key].project]
  enabled    = true
  blocking   = true

  settings {
    auto_reviewer_ids = [azuredevops_group.persona["security"].group_id]
    path_filters      = each.value
    # Security's approval must come from Security, not from the author.
    submitter_can_vote = false
    message            = "Security & compliance reviews network and onboarding changes."

    scope {
      repository_id  = azuredevops_git_repository.this[each.key].id
      repository_ref = "refs/heads/main"
      match_type     = "Exact"
    }

    dynamic "scope" {
      for_each = each.key == local.template_repository ? [local.release_branch_prefix] : []
      content {
        repository_id  = azuredevops_git_repository.this[each.key].id
        repository_ref = scope.value
        match_type     = "Prefix"
      }
    }
  }
}
