locals {
  environments = ["dev", "prod"]

  suffix             = module.naming_shared.suffix
  shared_names       = module.naming_shared.shared
  platform_names     = { for env in local.environments : env => module.naming[env].platform }
  agent_names        = { for k, n in module.naming_workload : k => n.landing_zone } # key "<code>-<env>"
  subscription_scope = "/subscriptions/${var.subscription_id}"

  # The organisation name, as Azure DevOps uses it in the project-scoped build identities (devops-cross-project.tf).
  ado_organization = one(regex("^https://dev\\.azure\\.com/(.+)$", var.azure_devops_org_url))

  # ------------------------------------------------------------------------------------------------ agent workloads (ADR-047, ADR-052)
  # One entry per agent workload: one project, one repository (several agents), one landing zone per environment.
  # `branch_policies` is the effective switch: the global one and the workload's own (false
  # while its new repository is still empty, so the first push is not refused).
  workloads = {
    for code, wl in var.agent_workloads : code => {
      repository_name            = wl.repository_name
      repository_key             = "agent-${code}"
      project_name               = coalesce(wl.project_name, "agent-${code}")
      developers_group           = "agent_${code}_developers"
      developers_group_object_id = wl.developers_group_object_id
      branch_policies            = var.enable_branch_policies && wl.branch_policies
    }
  }

  # ------------------------------------------------------------------------------------------------ tags (brief §4)
  base_tags = {
    repo                = "aiplz-platform"
    managed_by          = "terraform"
    data_classification = "synthetic"
    cost_center         = "ai-gateway-lab"
  }
  platform_tags = {
    for env in concat(["shared"], local.environments) : env => merge(var.extra_tags, local.base_tags, {
      workload = "aiplz"
      env      = env
      owner    = "grp-aiplz-platform-engineers"
    })
  }
  # agent_tags[<code>][shared|dev|prod]
  agent_tags = {
    for code in keys(local.workloads) : code => {
      for env in concat(["shared"], local.environments) : env => merge(var.extra_tags, local.base_tags, {
        workload = "agent-${code}"
        env      = env
        owner    = local.persona_group_names[local.workloads[code].developers_group]
      })
    }
  }

  # ------------------------------------------------------------------------------------------------ Azure DevOps projects
  # The platform team's project (aiplz-platform, aiplz-gateway-config) and one project per agent workload (ADR-047, ADR-052).
  # Key: platform, or the workload code (2-6 characters, so never "platform").
  projects = merge(
    { platform = { name = var.azure_devops_project_name } },
    { for code, wl in local.workloads : code => { name = wl.project_name } },
  )
  project_ids = merge(
    { platform = azuredevops_project.lab.id },
    { for code, p in azuredevops_project.workload : code => p.id },
  )

  # ------------------------------------------------------------------------------------------------ repositories
  # The repositories by persona (ADR-002): the platform team's two, then one per agent workload (key agent-<code>).
  # `project` is a key of local.projects; `pipeline_names` holds per environment the identity, service connection and
  # environment names of the naming module; `variable_prefix` is the prefix of the variable-group entries (brief
  # §5.4); `owner_group` is a key of local.persona_group_names.
  repositories = merge(
    {
      platform = {
        name            = "aiplz-platform"
        project         = "platform"
        pipeline_names  = { for env in local.environments : env => module.naming[env].pipelines.platform }
        variable_prefix = "PLATFORM"
        state_container = local.shared_names.state_containers.platform
        owner_group     = "platform_engineers"
        tags_workload   = "aiplz"
        branch_policies = var.enable_branch_policies
      }
      gwcfg = {
        name            = "aiplz-gateway-config"
        project         = "platform"
        pipeline_names  = { for env in local.environments : env => module.naming[env].pipelines.gwcfg }
        variable_prefix = "GWCFG"
        state_container = local.shared_names.state_containers.gateway_config
        owner_group     = "gateway_operators"
        tags_workload   = "aiplz"
        branch_policies = var.enable_branch_policies
      }
    },
    {
      for code, wl in local.workloads : wl.repository_key => {
        name            = wl.repository_name
        project         = code
        pipeline_names  = { for env in local.environments : env => module.naming_workload["${code}-${env}"].pipelines[wl.repository_key] }
        variable_prefix = "AGENT_${upper(code)}"
        state_container = local.agent_names["${code}-dev"].state_container
        owner_group     = wl.developers_group
        tags_workload   = "agent-${code}"
        branch_policies = wl.branch_policies
      }
    },
  )

  # Display names of the groups that work in Azure DevOps or hold Azure roles: the platform personas and each agent
  # team's developers (agent_<code>_developers = grp-agent-<code>-devs).
  persona_group_names = merge(
    {
      platform_engineers = "grp-aiplz-platform-engineers"
      gateway_operators  = "grp-aiplz-gateway-operators"
      security           = "grp-aiplz-security"
      finops             = "grp-aiplz-finops"
    },
    { for code, wl in local.workloads : wl.developers_group => "grp-agent-${code}-devs" },
  )
  group_object_ids = merge(
    var.persona_group_object_ids,
    { for wl in values(local.workloads) : wl.developers_group => wl.developers_group_object_id },
  )

  # ------------------------------------------------------------------------------------------------ pipeline identities
  # 4 per repository: plan/apply x dev/prod (ADR-022). Key: <repository>-<role>-<env>, e.g. agent-sta-apply-prod.
  pipeline_identities = {
    for t in setproduct(keys(local.repositories), ["plan", "apply"], local.environments) :
    "${t[0]}-${t[1]}-${t[2]}" => {
      repository              = t[0]
      project                 = local.repositories[t[0]].project
      role                    = t[1]
      environment             = t[2]
      identity_name           = local.repositories[t[0]].pipeline_names[t[2]]["${t[1]}_identity"]
      service_connection_name = local.repositories[t[0]].pipeline_names[t[2]]["${t[1]}_service_connection"]
      variable_prefix         = "${local.repositories[t[0]].variable_prefix}_${upper(t[1])}"
      state_container         = local.repositories[t[0]].state_container
    }
  }

  # ------------------------------------------------------------------------------------------------ resource groups
  # Mini vending (brief §5.1): stacks never create resource groups. The network resource groups are a separate
  # resource because they carry the lab-state tag (ADR-029). Agent keys: agent-<code>-shared, agent-<code>-<env>.
  resource_groups = merge(
    {
      tfstate = { name = local.shared_names.state_resource_group, tags = local.platform_tags["shared"] }
      cicd    = { name = local.shared_names.cicd_resource_group, tags = local.platform_tags["shared"] }
    },
    merge([
      for env in local.environments : {
        "monitoring-${env}"  = { name = local.platform_names[env].resource_groups.monitoring, tags = local.platform_tags[env] }
        "ai-services-${env}" = { name = local.platform_names[env].resource_groups.ai_services, tags = local.platform_tags[env] }
        "gateway-${env}"     = { name = local.platform_names[env].resource_groups.gateway, tags = local.platform_tags[env] }
      }
    ]...),
    {
      for code in keys(local.workloads) : "agent-${code}-shared" => {
        name = local.agent_names["${code}-dev"].shared_resource_group, tags = local.agent_tags[code]["shared"]
      }
    },
    {
      for t in setproduct(keys(local.workloads), local.environments) : "agent-${t[0]}-${t[1]}" => {
        name = local.agent_names["${t[0]}-${t[1]}"].resource_group, tags = local.agent_tags[t[0]][t[1]]
      }
    },
  )

  resource_group_ids = merge(
    { for k, rg in azurerm_resource_group.this : k => rg.id },
    { for env, rg in azurerm_resource_group.network : "network-${env}" => rg.id },
  )

  # ------------------------------------------------------------------------------------------------ state containers
  # One container per repository plus the bootstrap's own (ADR-011, ADR-030). Agent keys: agent-<code>.
  state_containers = merge(
    {
      bootstrap = local.shared_names.state_containers.bootstrap
      platform  = local.repositories.platform.state_container
      gwcfg     = local.repositories.gwcfg.state_container
    },
    { for wl in values(local.workloads) : wl.repository_key => local.repositories[wl.repository_key].state_container },
  )
  state_container_scopes = {
    for k, name in local.state_containers : k => "${azurerm_storage_account.state.id}/blobServices/default/containers/${name}"
  }
  bootstrap_state_key = "bootstrap/bootstrap.tfstate"
}
