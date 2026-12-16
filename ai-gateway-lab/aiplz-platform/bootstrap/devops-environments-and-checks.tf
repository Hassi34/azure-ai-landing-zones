# Azure DevOps environments <repo>-<env> (data.py ADO_ENVS), each in its repository's project (ADR-047): deployment
# jobs target them, so an approval on a -prod environment pauses every prod apply. Teardown is a plain job and never
# waits (ADR-028); the prod apply service connections are protected instead by branch control (only main) and by
# pipeline authorisation (devops-authorizations.tf).

locals {
  # Key <repository>-<env>: platform-dev, gwcfg-prod, agent-sta-dev, ...
  ado_environments = {
    for t in setproduct(keys(local.repositories), local.environments) : "${t[0]}-${t[1]}" => {
      repository  = t[0]
      project     = local.repositories[t[0]].project
      environment = t[1]
      name        = local.repositories[t[0]].pipeline_names[t[1]].environment
    }
  }

  # data.py ADO_ENVS: Platform engineers + Security; Gateway operators + Security; the workload's team + Platform engineers.
  prod_approvers = merge(
    {
      platform = ["platform_engineers", "security"]
      gwcfg    = ["gateway_operators", "security"]
    },
    { for wl in values(local.workloads) : wl.repository_key => [wl.developers_group, "platform_engineers"] },
  )
}

resource "azuredevops_environment" "this" {
  for_each = local.ado_environments

  project_id  = local.project_ids[each.value.project]
  name        = each.value.name
  description = "${local.repositories[each.value.repository].name} in ${each.value.environment}: target of its deployment jobs (CD, ${each.value.project == "platform" ? "lab-up" : "${local.repositories[each.value.repository].name}-up"}). Managed by aiplz-platform/bootstrap."
}

resource "azuredevops_check_approval" "prod" {
  for_each = local.prod_approvers

  project_id           = local.project_ids[local.repositories[each.key].project]
  target_resource_type = "environment"
  target_resource_id   = azuredevops_environment.this["${each.key}-prod"].id

  approvers = [for g in each.value : local.ado_groups[g].group_id]
  # 0 = every listed group must approve (four-eyes); 1 = any one of them (solo lab, the default).
  minimum_required_approvers = var.approvals_require_every_group ? 0 : 1
  # Solo lab: you start the run and approve it (guide page 09, "you play every approver").
  requester_can_approve = true
  instructions          = "Read the plan summary of this stage (run summary, artifact plan-*) before approving. Approvers: ${join(" + ", [for g in each.value : local.persona_group_names[g]])}."
  timeout               = var.approval_timeout_minutes
}

# Prod apply connections work only for runs of main (with aiplz-platform's templates from a protected release branch,
# for the gateway-config and agent pipelines). Their deployment jobs also wait for the environment approval;
# the plain teardown jobs of lab-down and <repo>-down do not, which is why this check sits on the connection
# (ADR-028). Protection is verified once the repository's branch policies exist (its effective switch).
resource "azuredevops_check_branch_control" "prod_apply" {
  for_each = { for k, v in local.pipeline_identities : k => v if v.role == "apply" && v.environment == "prod" }

  project_id           = local.project_ids[each.value.project]
  target_resource_type = "endpoint"
  target_resource_id   = azuredevops_serviceendpoint_azurerm.pipeline[each.key].id
  display_name         = each.value.repository == local.template_repository ? "Only main may use ${each.value.service_connection_name}" : "Only main and platform release branches may use ${each.value.service_connection_name}"
  # The check verifies every repository a run uses (Learn: Approvals and checks, Branch control). The gateway-config and
  # agent pipelines also check out aiplz-platform's templates from its protected release branch (ADR-054); a run of
  # aiplz-platform itself from a release branch would deploy old platform code, so its own connection stays main-only.
  allowed_branches = each.value.repository == local.template_repository ? "refs/heads/main" : "refs/heads/main,${local.release_branch_prefix}/*"
  # Once branch policies are on (guide 2.4), also require main to be protected by them.
  verify_branch_protection         = local.repositories[each.value.repository].branch_policies
  ignore_unknown_protection_status = false
}
