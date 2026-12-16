# ---------------------------------------------------------------------------------------------- onboarding values
# What the gateway operator puts into aiplz-gateway-config (ADR-037, aiplz-platform ADR-052): the landing zone's
# attachment file once, then one onboarding file per agent that references it.
output "landing_zone_attachment" {
  description = "Values for the landing zone's attachment file, aiplz-gateway-config/onboarding/<env>/landing-zones/sta.yaml: landing_zone, env, owner_group, data_boundary (phi | non-phi) and network.vnet_id. One peering and one DNS link for the whole workload."
  value = {
    landing_zone  = local.workload_code
    env           = var.environment
    owner_group   = local.owner_group
    data_boundary = var.data_boundary
    network       = { vnet_id = module.landing_zone.vnet_id }
  }
}

output "onboarding" {
  description = "Per agent of this environment, values for its onboarding file aiplz-gateway-config/onboarding/<env>/<agent>.yaml: app, kind (app for a container agent, foundry-project for a Foundry agent), env, owner_group, data_origin, landing_zone, callers (the agent's own identity or Foundry project), models and data_protection.data_classification. The gateway operator adds limits and content_safety."
  value = {
    for name, a in local.agents : name => {
      app          = name
      kind         = a.kind == "container" ? "app" : "foundry-project"
      env          = var.environment
      owner_group  = local.owner_group
      data_origin  = "synthetic"
      landing_zone = local.workload_code
      callers = [{
        name      = module.landing_zone.agents[name].identity_name
        object_id = module.landing_zone.agents[name].principal_id
      }]
      models          = a.models
      data_protection = { data_classification = a.data_classification }
    }
  }
}

output "probe_identity_principal_id" {
  description = "Object ID of the landing zone's probe identity: must NOT appear in any onboarding file (test T4)."
  value       = module.landing_zone.probe_identity_principal_id
}

output "vnet_id" {
  description = "Resource ID of the landing zone's VNet: network.vnet_id of its attachment file."
  value       = module.landing_zone.vnet_id
}

output "vnet_name" {
  description = "Name of the landing zone's VNet."
  value       = module.landing_zone.vnet_name
}

# ---------------------------------------------------------------------------------------------- pipeline
output "resource_group_name" {
  description = "Resource group of the landing zone, its agents' apps and jobs (for az containerapp job start)."
  value       = module.landing_zone.resource_group_name
}

output "agents" {
  description = "Per agent of this environment (the pipelines read it from the state): kind, code, and for a container agent container_app_name, container_app_fqdn, test_job_name, image, runtime_active (its app and job exist: runtime on and an image digest) and gateway_key_secret_uri (where it reads its gateway key, ADR-053; never the key); for a Foundry agent its project (name, endpoint, connection_name, model_references for T12)."
  value = {
    for name, a in local.agents : name => {
      kind                   = a.kind
      code                   = a.code
      runtime_active         = contains(keys(local.running), name)
      container_app_name     = contains(keys(local.running), name) ? azurerm_container_app.agent[name].name : null
      container_app_fqdn     = contains(keys(local.running), name) ? azurerm_container_app.agent[name].ingress[0].fqdn : null
      test_job_name          = contains(keys(local.running), name) ? azurerm_container_app_job.smoke[name].name : null
      image                  = lookup(var.images, name, "")
      gateway_key_secret_uri = try(module.landing_zone.agents[name].container.gateway_key_secret_uri, null)
      foundry                = module.landing_zone.agents[name].foundry
    }
  }
}

output "runtime_active" {
  description = "True when at least one agent's app and smoke job exist (runtime_enabled and an image digest)."
  value       = length(local.running) > 0
}

output "foundry" {
  description = "The landing zone's Foundry resource (null without a Foundry agent in this environment): account name, setup and, for standard, the stores its projects share."
  value       = module.landing_zone.foundry
}
