# =============================================================================
# What the workload adds to the template's landing zone, per container agent (aiplz-platform ADR-052): its Container
# App and its in-VNet smoke test (a Container Apps job), both from the agent's own image digest (ADR-044), both only
# while the runtime is on and an image is known for that agent. Neither has a secret: the agent's own identity (from
# the template) pulls its image, gets its gateway token and reads its gateway key from the landing zone's Key Vault at
# run time (GATEWAY_KEY_SECRET_URI, aiplz-platform ADR-053), so each agent is a separate caller of the gateway. Both set
# the template's telemetry contract (module.landing_zone.telemetry_env, aiplz-platform ADR-049): traced to the platform
# App Insights, no message content in the agents' spans; only their service names (the agent name) are written here.
# =============================================================================

locals {
  # Settings every container agent and its job share (lab guide page 07, brief 5.12); AZURE_CLIENT_ID is each agent's.
  gateway_env = {
    GATEWAY_URL          = local.gateway_url
    GATEWAY_AUDIENCE     = local.gateway_audience
    CHAT_DEPLOYMENT      = var.chat_deployment
    EMBEDDING_DEPLOYMENT = var.embedding_deployment
    OPENAI_API_VERSION   = var.openai_api_version
  }

  app_env = {
    for name, a in local.running : name => merge(a.settings, local.gateway_env, {
      AZURE_CLIENT_ID        = module.landing_zone.agents[name].container.client_id
      GATEWAY_KEY_SECRET_URI = module.landing_zone.agents[name].container.gateway_key_secret_uri
      OTEL_SERVICE_NAME      = name
    })
  }

  job_env = {
    for name, a in local.running : name => merge(local.gateway_env, {
      AZURE_CLIENT_ID        = module.landing_zone.agents[name].container.client_id
      GATEWAY_KEY_SECRET_URI = module.landing_zone.agents[name].container.gateway_key_secret_uri
      PROBE_CLIENT_ID        = module.landing_zone.probe_identity_client_id
      FOUNDRY_HOST           = local.foundry_host
      GATEWAY_SUBNET_CIDR    = var.gateway_subnet_cidr
      SMOKE_ENVIRONMENT      = var.environment
      T5_MAX_REQUESTS        = tostring(var.t5_max_requests)
      OTEL_SERVICE_NAME      = "${name}-smoke"
    })
  }
}

resource "azurerm_container_app" "agent" {
  for_each = local.running

  name                         = local.agent_names[each.value.code].container_app
  resource_group_name          = module.landing_zone.resource_group_name
  container_app_environment_id = module.landing_zone.container_app_environment_id
  revision_mode                = "Single"
  workload_profile_name        = "Consumption"
  max_inactive_revisions       = 2
  tags                         = merge(local.tags, { agent = each.key })

  identity {
    type         = "UserAssigned"
    identity_ids = [module.landing_zone.agents[each.key].container.identity_id]
  }

  # Managed pull with the agent's identity (AcrPull from the template): no admin user, no password.
  registry {
    server   = data.azurerm_container_registry.shared.login_server
    identity = module.landing_zone.agents[each.key].container.identity_id
  }

  # Environment-internal ingress: reachable from the jobs and agents in the same environment, never from outside it
  # (the environment itself is internal, so there is no public address either).
  ingress {
    external_enabled           = false
    target_port                = 8080
    transport                  = "auto"
    allow_insecure_connections = false

    traffic_weight {
      percentage      = 100
      latest_revision = true
    }
  }

  template {
    # Scale to zero between questions (ADR-045); HTTP requests wake it.
    min_replicas = 0
    max_replicas = each.value.max_replicas

    http_scale_rule {
      name                = "http"
      concurrent_requests = "10"
    }

    container {
      name   = each.key
      image  = var.images[each.key]
      cpu    = 0.5
      memory = "1Gi"

      dynamic "env" {
        for_each = local.app_env[each.key]
        content {
          name  = env.key
          value = env.value
        }
      }

      # The template's telemetry contract. Sensitive as a whole (the connection string, an identifier rather than a
      # credential: ingestion uses the app identity), so plans hide it.
      dynamic "env" {
        for_each = module.landing_zone.telemetry_env
        content {
          name  = env.key
          value = env.value
        }
      }

      # All three probes use /healthz: a new agent is deployed before its onboarding attaches it to the gateway, so a
      # probe on /readyz (embeddings loaded) would fail that revision (ADR-045, ADR-047). Every container agent serves
      # /healthz on 8080 (the workload's container contract, README).
      startup_probe {
        transport               = "HTTP"
        port                    = 8080
        path                    = "/healthz"
        interval_seconds        = 2
        timeout                 = 2
        failure_count_threshold = 30
      }

      liveness_probe {
        transport               = "HTTP"
        port                    = 8080
        path                    = "/healthz"
        interval_seconds        = 30
        timeout                 = 5
        failure_count_threshold = 3
      }

      readiness_probe {
        transport               = "HTTP"
        port                    = 8080
        path                    = "/healthz"
        interval_seconds        = 10
        timeout                 = 5
        failure_count_threshold = 3
        success_count_threshold = 1
      }
    }
  }

  lifecycle {
    precondition {
      condition     = startswith(var.images[each.key], "${data.azurerm_container_registry.shared.login_server}/")
      error_message = "The image of ${each.key} must come from the workload's registry ${data.azurerm_container_registry.shared.login_server} (managed pull with the agent's identity)."
    }
    precondition {
      condition     = module.landing_zone.container_app_environment_id != null
      error_message = "The Container Apps environment is off: the template creates it only while runtime_enabled is true."
    }
  }
}

# Each container agent's in-VNet smoke test (ADR-023). Started by the pipeline with `az containerapp job start`, one
# job per agent; it runs `python -m smoke` from the agent's image with the agent's identity (for the staff assistant:
# T1, T3, T5, T6, T11, the app check) and the landing zone's probe identity (T4), then exits 0 or 1.
resource "azurerm_container_app_job" "smoke" {
  for_each = local.running

  name                         = local.agent_names[each.value.code].test_job
  location                     = var.location
  resource_group_name          = module.landing_zone.resource_group_name
  container_app_environment_id = module.landing_zone.container_app_environment_id
  workload_profile_name        = "Consumption"
  replica_timeout_in_seconds   = var.smoke_timeout_seconds
  replica_retry_limit          = 0 # a failed smoke test must fail loudly, never pass on a retry
  tags                         = merge(local.tags, { agent = each.key })

  manual_trigger_config {
    parallelism              = 1
    replica_completion_count = 1
  }

  identity {
    type         = "UserAssigned"
    identity_ids = [module.landing_zone.agents[each.key].container.identity_id, module.landing_zone.probe_identity_id]
  }

  registry {
    server   = data.azurerm_container_registry.shared.login_server
    identity = module.landing_zone.agents[each.key].container.identity_id
  }

  template {
    container {
      name    = "smoke"
      image   = var.images[each.key]
      command = ["python", "-m", "smoke"]
      cpu     = 0.25
      memory  = "0.5Gi"

      dynamic "env" {
        for_each = merge(local.job_env[each.key], {
          APP_URL = "https://${azurerm_container_app.agent[each.key].ingress[0].fqdn}"
        })
        content {
          name  = env.key
          value = env.value
        }
      }

      dynamic "env" {
        for_each = module.landing_zone.telemetry_env
        content {
          name  = env.key
          value = env.value
        }
      }
    }
  }
}
