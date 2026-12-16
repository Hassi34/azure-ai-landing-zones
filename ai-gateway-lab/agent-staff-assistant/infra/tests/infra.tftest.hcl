# Offline tests of the infra/ root (mocked azurerm, plan only). The template module is replaced by its documented
# outputs (brief 5.7) so these runs check this repository's wiring: runtime on/off, missing images, names, env vars,
# identities, probes, several agents in one landing zone (aiplz-platform ADR-052), onboarding values and validation.
# template.tftest.hcl runs the real template module.

mock_provider "azurerm" {
  mock_data "azurerm_client_config" {
    defaults = {
      subscription_id = "00000000-0000-0000-0000-000000000001"
      tenant_id       = "00000000-0000-0000-0000-000000000002"
    }
  }
  mock_data "azurerm_container_registry" {
    defaults = {
      id           = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-shared-eus2/providers/Microsoft.ContainerRegistry/registries/cragentstaabcde"
      login_server = "cragentstaabcde.azurecr.io"
    }
  }
  mock_data "azurerm_application_insights" {
    defaults = {
      id                = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Insights/components/appi-aiplz-dev-eus2"
      connection_string = "InstrumentationKey=00000000-0000-0000-0000-00000000000a;IngestionEndpoint=https://eastus2-3.in.applicationinsights.azure.com/"
    }
  }
}

override_module {
  target = module.landing_zone
  outputs = {
    vnet_id    = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-agent-sta-dev-eus2"
    vnet_name  = "vnet-agent-sta-dev-eus2"
    subnet_ids = { container_apps = "snet-aca-id", private_endpoints = "snet-pe-id" }
    agents = {
      staff-assistant = {
        kind          = "container"
        code          = "asst"
        principal_id  = "aaaaaaaa-0000-0000-0000-000000000001"
        identity_name = "id-agent-sta-asst-dev-eus2"
        container = {
          identity_id        = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-agent-sta-asst-dev-eus2"
          client_id          = "aaaaaaaa-0000-0000-0000-000000000002"
          container_app_name = "ca-agent-sta-asst-dev"
          test_job_name      = "caj-agent-sta-asst-test-dev"
          # The agent's gateway key in the landing zone's Key Vault (aiplz-platform ADR-053): a URI, never a value.
          gateway_key_secret_uri = "https://kvagentstadevabcde.vault.azure.net/secrets/aiplz-gateway-key-staff-assistant"
        }
        foundry = null
      }
    }
    probe_identity_id                        = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-agent-sta-probe-dev-eus2"
    probe_identity_principal_id              = "bbbbbbbb-0000-0000-0000-000000000001"
    probe_identity_client_id                 = "bbbbbbbb-0000-0000-0000-000000000002"
    container_app_environment_id             = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.App/managedEnvironments/cae-agent-sta-dev-eus2"
    container_app_environment_default_domain = "example.eastus2.azurecontainerapps.io"
    log_analytics_workspace_id               = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.OperationalInsights/workspaces/log-agent-sta-dev-eus2"
    resource_group_name                      = "rg-agent-sta-dev-eus2"
    telemetry_env = {
      APPLICATIONINSIGHTS_CONNECTION_STRING = "InstrumentationKey=00000000-0000-0000-0000-00000000000a;IngestionEndpoint=https://eastus2-3.in.applicationinsights.azure.com/"
      ENABLE_INSTRUMENTATION                = "true"
      ENABLE_SENSITIVE_DATA                 = "false"
      OTEL_RESOURCE_ATTRIBUTES              = "deployment.environment=dev,service.namespace=agent-sta"
    }
    foundry = null
  }
}

variables {
  subscription_id             = "00000000-0000-0000-0000-000000000001"
  tenant_id                   = "00000000-0000-0000-0000-000000000002"
  environment                 = "dev"
  name_suffix                 = "abcde"
  gateway_config_principal_id = "cccccccc-0000-0000-0000-000000000001"

  address_space                 = "10.60.4.0/22"
  subnet_container_apps_cidr    = "10.60.4.0/26"
  subnet_private_endpoints_cidr = "10.60.4.64/27"
  gateway_subnet_cidr           = "10.60.0.64/26"

  digest = "cragentstaabcde.azurecr.io/staff-assistant@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
  images = { staff-assistant = "cragentstaabcde.azurecr.io/staff-assistant@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef" }
}

# ---------------------------------------------------------------------------------------------- runtime off / no image
run "runtime_off_keeps_only_the_landing_zone" {
  command = plan

  variables {
    runtime_enabled = false
  }

  assert {
    condition     = length(azurerm_container_app.agent) == 0 && length(azurerm_container_app_job.smoke) == 0
    error_message = "With the runtime off there must be no app and no job."
  }
  assert {
    condition     = output.runtime_active == false && output.agents["staff-assistant"].runtime_active == false && output.agents["staff-assistant"].test_job_name == null && output.agents["staff-assistant"].container_app_name == null
    error_message = "Outputs must say the runtime is off."
  }
}

run "runtime_on_without_an_image_is_landing_zone_only" {
  command = plan

  variables {
    runtime_enabled = true
    images          = { staff-assistant = "" }
  }

  assert {
    condition     = length(azurerm_container_app.agent) == 0 && length(azurerm_container_app_job.smoke) == 0 && output.runtime_active == false
    error_message = "No image digest yet (no env tag): landing zone only (brief 5.9)."
  }
}

# ---------------------------------------------------------------------------------------------- runtime on
run "runtime_on_creates_the_app_and_the_job" {
  command = plan

  variables {
    runtime_enabled = true
  }

  assert {
    condition     = azurerm_container_app.agent["staff-assistant"].name == "ca-agent-sta-asst-dev" && azurerm_container_app_job.smoke["staff-assistant"].name == "caj-agent-sta-asst-test-dev"
    error_message = "App and job names must follow data.py RES (ca-agent-sta-asst-dev, caj-agent-sta-asst-test-dev): workload code and agent code."
  }
  assert {
    condition     = azurerm_container_app.agent["staff-assistant"].resource_group_name == "rg-agent-sta-dev-eus2" && azurerm_container_app_job.smoke["staff-assistant"].resource_group_name == "rg-agent-sta-dev-eus2"
    error_message = "App and job live in the landing zone's resource group."
  }
  assert {
    condition     = azurerm_container_app.agent["staff-assistant"].template[0].container[0].image == var.digest && azurerm_container_app_job.smoke["staff-assistant"].template[0].container[0].image == var.digest
    error_message = "The agent's app and job run its image digest (ADR-044)."
  }
  assert {
    condition     = azurerm_container_app.agent["staff-assistant"].ingress[0].external_enabled == false && azurerm_container_app.agent["staff-assistant"].ingress[0].target_port == 8080 && azurerm_container_app.agent["staff-assistant"].ingress[0].allow_insecure_connections == false
    error_message = "Ingress must be environment-internal on 8080, HTTPS only."
  }
  assert {
    condition     = azurerm_container_app.agent["staff-assistant"].template[0].min_replicas == 0 && azurerm_container_app.agent["staff-assistant"].template[0].max_replicas == 2
    error_message = "The app scales from 0 to 2 replicas (ADR-045)."
  }
  assert {
    condition     = azurerm_container_app.agent["staff-assistant"].identity[0].type == "UserAssigned" && azurerm_container_app.agent["staff-assistant"].identity[0].identity_ids == toset([module.landing_zone.agents["staff-assistant"].container.identity_id])
    error_message = "The app runs as its agent's identity only."
  }
  assert {
    condition     = azurerm_container_app.agent["staff-assistant"].registry[0].server == "cragentstaabcde.azurecr.io" && azurerm_container_app.agent["staff-assistant"].registry[0].identity == module.landing_zone.agents["staff-assistant"].container.identity_id
    error_message = "The image is pulled from the workload's registry with the agent's identity (no admin user, no password)."
  }
  assert {
    condition = alltrue([
      azurerm_container_app.agent["staff-assistant"].template[0].container[0].startup_probe[0].path == "/healthz",
      azurerm_container_app.agent["staff-assistant"].template[0].container[0].liveness_probe[0].path == "/healthz",
      azurerm_container_app.agent["staff-assistant"].template[0].container[0].readiness_probe[0].path == "/healthz",
    ])
    error_message = "Probes must not depend on the gateway (ADR-045)."
  }
}

run "app_environment_variables" {
  command = plan

  variables {
    runtime_enabled = true
  }

  assert {
    condition = {
      for e in azurerm_container_app.agent["staff-assistant"].template[0].container[0].env : e.name => e.value if !contains(keys(module.landing_zone.telemetry_env), e.name)
      } == {
      GATEWAY_URL            = "https://apim-aiplz-dev-eus2-abcde.azure-api.net"
      GATEWAY_AUDIENCE       = "api://app-aigw-dev"
      AZURE_CLIENT_ID        = "aaaaaaaa-0000-0000-0000-000000000002"
      CHAT_DEPLOYMENT        = "gpt-5-mini"
      EMBEDDING_DEPLOYMENT   = "text-embedding-3-small"
      OPENAI_API_VERSION     = "2024-10-21"
      GATEWAY_KEY_SECRET_URI = "https://kvagentstadevabcde.vault.azure.net/secrets/aiplz-gateway-key-staff-assistant"
      TOP_K                  = "3"
      OTEL_SERVICE_NAME      = "staff-assistant"
    }
    error_message = "The app's own environment variables must match lab guide page 07 / brief 5.12 (its service name only, no telemetry settings of its own)."
  }
  assert {
    condition = jsonencode({
      for e in azurerm_container_app.agent["staff-assistant"].template[0].container[0].env : e.name => e.value if contains(keys(module.landing_zone.telemetry_env), e.name)
    }) == jsonencode(module.landing_zone.telemetry_env)
    error_message = "The app sets the template's telemetry contract unchanged: platform App Insights, instrumentation on, sensitive data off (aiplz-platform ADR-049)."
  }
  assert {
    condition     = length([for e in azurerm_container_app.agent["staff-assistant"].template[0].container[0].env : e if can(regex("(?i)key|secret|password", e.name)) && e.name != "GATEWAY_KEY_SECRET_URI"]) == 0
    error_message = "No key, secret or password in the app's environment: only the URI of its gateway key's secret, which the app reads at run time with its own identity (ADR-053)."
  }
  assert {
    condition     = alltrue([for e in azurerm_container_app.agent["staff-assistant"].template[0].container[0].env : e.secret_name == null || e.secret_name == ""]) && length(azurerm_container_app.agent["staff-assistant"].secret) == 0
    error_message = "The app has no Container Apps secret: its gateway key stays in Key Vault (ADR-053)."
  }
}

run "smoke_job" {
  command = plan

  variables {
    runtime_enabled = true
  }

  assert {
    condition     = azurerm_container_app_job.smoke["staff-assistant"].template[0].container[0].command == tolist(["python", "-m", "smoke"])
    error_message = "The job runs the smoke package from the app image."
  }
  assert {
    condition     = azurerm_container_app_job.smoke["staff-assistant"].replica_retry_limit == 0 && azurerm_container_app_job.smoke["staff-assistant"].replica_timeout_in_seconds == 600
    error_message = "The smoke job must not retry and must finish within the pipeline's 15-minute wait."
  }
  assert {
    condition     = azurerm_container_app_job.smoke["staff-assistant"].manual_trigger_config[0].parallelism == 1 && azurerm_container_app_job.smoke["staff-assistant"].manual_trigger_config[0].replica_completion_count == 1
    error_message = "The job is manual-trigger, one replica."
  }
  assert {
    condition     = azurerm_container_app_job.smoke["staff-assistant"].identity[0].identity_ids == toset([module.landing_zone.agents["staff-assistant"].container.identity_id, module.landing_zone.probe_identity_id])
    error_message = "The job carries the agent's identity (T1, T3, T5, T6) and the landing zone's probe identity (T4)."
  }
  assert {
    condition = {
      for e in azurerm_container_app_job.smoke["staff-assistant"].template[0].container[0].env : e.name => e.value if e.name != "APP_URL" && !contains(keys(module.landing_zone.telemetry_env), e.name)
      } == {
      GATEWAY_URL          = "https://apim-aiplz-dev-eus2-abcde.azure-api.net"
      GATEWAY_AUDIENCE     = "api://app-aigw-dev"
      AZURE_CLIENT_ID      = "aaaaaaaa-0000-0000-0000-000000000002"
      PROBE_CLIENT_ID      = "bbbbbbbb-0000-0000-0000-000000000002"
      CHAT_DEPLOYMENT      = "gpt-5-mini"
      EMBEDDING_DEPLOYMENT = "text-embedding-3-small"
      OPENAI_API_VERSION   = "2024-10-21"
      FOUNDRY_HOST         = "aif-aiplz-dev-eus2-abcde.cognitiveservices.azure.com"
      GATEWAY_SUBNET_CIDR  = "10.60.0.64/26"
      SMOKE_ENVIRONMENT    = "dev"
      T5_MAX_REQUESTS      = "30"
      OTEL_SERVICE_NAME    = "staff-assistant-smoke"
      # The job reads the agent's key with the agent's identity (T1, T3, T4, T5, T6, T11) and calls once without it (T14).
      GATEWAY_KEY_SECRET_URI = "https://kvagentstadevabcde.vault.azure.net/secrets/aiplz-gateway-key-staff-assistant"
    }
    error_message = "The smoke job's own environment variables must match brief 5.12."
  }
  assert {
    condition = jsonencode({
      for e in azurerm_container_app_job.smoke["staff-assistant"].template[0].container[0].env : e.name => e.value if contains(keys(module.landing_zone.telemetry_env), e.name)
    }) == jsonencode(module.landing_zone.telemetry_env)
    error_message = "The smoke job sets the template's telemetry contract too (aiplz-platform ADR-049)."
  }
}

# ---------------------------------------------------------------------------------------------- tags and onboarding
run "tags_and_onboarding_values" {
  command = plan

  variables {
    runtime_enabled = true
    extra_tags      = { workload = "override-attempt", purpose = "test" }
  }

  assert {
    condition = azurerm_container_app.agent["staff-assistant"].tags == tomap({
      workload            = "agent-sta"
      env                 = "dev"
      owner               = "grp-agent-sta-devs"
      repo                = "agent-staff-assistant"
      managed_by          = "terraform"
      data_classification = "synthetic"
      cost_center         = "ai-gateway-lab"
      purpose             = "test"
      agent               = "staff-assistant"
    })
    error_message = "Required tags are set and cannot be overridden by extra_tags."
  }
  assert {
    condition = (
      output.onboarding["staff-assistant"].app == "staff-assistant" && output.onboarding["staff-assistant"].kind == "app" &&
      output.onboarding["staff-assistant"].callers[0].object_id == "aaaaaaaa-0000-0000-0000-000000000001" &&
      output.onboarding["staff-assistant"].callers[0].name == "id-agent-sta-asst-dev-eus2"
    )
    error_message = "The agent's onboarding values name its own identity's object ID."
  }
  assert {
    condition = (
      output.onboarding["staff-assistant"].landing_zone == "sta" && !can(output.onboarding["staff-assistant"].network) &&
      output.landing_zone_attachment == {
        landing_zone  = "sta"
        env           = "dev"
        owner_group   = "grp-agent-sta-devs"
        data_boundary = "non-phi"
        network       = { vnet_id = module.landing_zone.vnet_id }
      } &&
      output.probe_identity_principal_id != output.onboarding["staff-assistant"].callers[0].object_id
    )
    error_message = "The agent references its landing zone; only the landing zone's attachment carries the VNet ID (one peering, ADR-052); the probe identity is a different principal."
  }
  assert {
    condition     = output.onboarding["staff-assistant"].data_origin == "synthetic" && output.onboarding["staff-assistant"].data_protection.data_classification == "confidential" && output.onboarding["staff-assistant"].models == tolist(["gpt-5-mini", "text-embedding-3-small"])
    error_message = "The onboarding values declare synthetic data classified confidential (the gateway's default for it: anonymize) and the agent's models."
  }
}

run "prod_names_follow_the_environment" {
  command = plan

  variables {
    environment     = "prod"
    runtime_enabled = true

    address_space                 = "10.60.20.0/22"
    subnet_container_apps_cidr    = "10.60.20.0/26"
    subnet_private_endpoints_cidr = "10.60.20.64/27"
    gateway_subnet_cidr           = "10.60.16.64/26"
  }

  assert {
    condition     = azurerm_container_app.agent["staff-assistant"].name == "ca-agent-sta-asst-prod" && azurerm_container_app_job.smoke["staff-assistant"].name == "caj-agent-sta-asst-test-prod"
    error_message = "Prod names must follow data.py RES."
  }
  assert {
    condition     = contains([for e in azurerm_container_app.agent["staff-assistant"].template[0].container[0].env : e.value], "https://apim-aiplz-prod-eus2-abcde.azure-api.net") && contains([for e in azurerm_container_app.agent["staff-assistant"].template[0].container[0].env : e.value], "api://app-aigw-prod")
    error_message = "Prod calls the prod gateway with the prod audience."
  }
}

# ---------------------------------------------------------------------------------------------- validation
run "image_must_be_a_digest" {
  command = plan

  variables {
    runtime_enabled = true
    images          = { staff-assistant = "cragentstaabcde.azurecr.io/staff-assistant:latest" }
  }

  expect_failures = [var.images]
}

run "an_agents_image_is_its_own_repository" {
  command = plan

  variables {
    runtime_enabled = true
    images          = { staff-assistant = "cragentstaabcde.azurecr.io/leave-planner@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef" }
  }

  expect_failures = [var.images]
}

run "images_name_container_agents_only" {
  command = plan

  variables {
    images = { ward-rota = "" }
  }

  expect_failures = [var.images]
}

run "image_must_come_from_the_workload_registry" {
  command = plan

  variables {
    runtime_enabled = true
    images          = { staff-assistant = "otherregistry1.azurecr.io/staff-assistant@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef" }
  }

  expect_failures = [azurerm_container_app.agent]
}

run "gateway_config_principal_must_be_a_guid" {
  command = plan

  variables {
    gateway_config_principal_id = "id-aiplz-gwcfg-apply-dev"
  }

  expect_failures = [var.gateway_config_principal_id]
}

run "environment_must_be_dev_or_prod" {
  command = plan

  variables {
    environment = "test"
  }

  expect_failures = [var.environment]
}

# ---------------------------------------------------------------------------------------------- several agents (ADR-052)
# One landing zone, two container agents and a Foundry agent: each container agent gets its own app, job, identity and
# image; the Foundry agent its own project; each gets its own onboarding values, all referencing the one landing zone.
run "two_container_agents_and_a_foundry_agent_in_one_landing_zone" {
  command = plan

  variables {
    runtime_enabled           = true
    foundry_allowed_ip_ranges = ["203.0.113.7/32"]
    agents = {
      staff-assistant = { kind = "container", code = "asst", models = ["gpt-5-mini", "text-embedding-3-small"], settings = { TOP_K = "3" } }
      leave-planner   = { kind = "container", code = "leave", models = ["gpt-5-mini"], max_replicas = 1 }
      policy-helper   = { kind = "foundry", code = "help", models = ["gpt-5-mini"], environments = ["dev"] }
    }
    images = {
      staff-assistant = "cragentstaabcde.azurecr.io/staff-assistant@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
      leave-planner   = "cragentstaabcde.azurecr.io/leave-planner@sha256:fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210"
    }
  }

  override_module {
    target = module.landing_zone
    outputs = {
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-agent-sta-dev-eus2"
      agents = {
        staff-assistant = {
          kind      = "container", code = "asst", principal_id = "aaaaaaaa-0000-0000-0000-000000000001", identity_name = "id-agent-sta-asst-dev-eus2", foundry = null
          container = { identity_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-agent-sta-asst-dev-eus2", client_id = "aaaaaaaa-0000-0000-0000-000000000002", container_app_name = "ca-agent-sta-asst-dev", test_job_name = "caj-agent-sta-asst-test-dev", gateway_key_secret_uri = "https://kvagentstadevabcde.vault.azure.net/secrets/aiplz-gateway-key-staff-assistant" }
        }
        leave-planner = {
          kind      = "container", code = "leave", principal_id = "cccccccc-1111-0000-0000-000000000001", identity_name = "id-agent-sta-leave-dev-eus2", foundry = null
          container = { identity_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-agent-sta-leave-dev-eus2", client_id = "cccccccc-1111-0000-0000-000000000002", container_app_name = "ca-agent-sta-leave-dev", test_job_name = "caj-agent-sta-leave-test-dev", gateway_key_secret_uri = "https://kvagentstadevabcde.vault.azure.net/secrets/aiplz-gateway-key-leave-planner" }
        }
        policy-helper = {
          kind    = "foundry", code = "help", principal_id = "dddddddd-0000-0000-0000-000000000001", identity_name = "proj-agent-sta-help-dev", container = null
          foundry = { project_name = "proj-agent-sta-help-dev", model_references = ["aiplz-gateway/gpt-5-mini"] }
        }
      }
      probe_identity_id            = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-agent-sta-probe-dev-eus2"
      probe_identity_client_id     = "bbbbbbbb-0000-0000-0000-000000000002"
      probe_identity_principal_id  = "bbbbbbbb-0000-0000-0000-000000000001"
      container_app_environment_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.App/managedEnvironments/cae-agent-sta-dev-eus2"
      resource_group_name          = "rg-agent-sta-dev-eus2"
      telemetry_env                = { ENABLE_SENSITIVE_DATA = "false" }
      foundry                      = { account_name = "aif-agent-sta-dev-eus2-abcde", setup = "basic", stores = null }
    }
  }

  assert {
    condition = (
      toset(keys(azurerm_container_app.agent)) == toset(["staff-assistant", "leave-planner"]) &&
      azurerm_container_app.agent["leave-planner"].name == "ca-agent-sta-leave-dev" &&
      azurerm_container_app_job.smoke["leave-planner"].name == "caj-agent-sta-leave-test-dev" &&
      azurerm_container_app.agent["leave-planner"].template[0].container[0].image == var.images["leave-planner"] &&
      azurerm_container_app.agent["leave-planner"].template[0].max_replicas == 1 &&
      azurerm_container_app.agent["leave-planner"].identity[0].identity_ids == toset(["/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-agent-sta-leave-dev-eus2"]) &&
      azurerm_container_app_job.smoke["leave-planner"].identity[0].identity_ids == toset(["/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-agent-sta-leave-dev-eus2", "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-agent-sta-probe-dev-eus2"])
    )
    error_message = "Each container agent gets its own app and job (names with its code), its own image digest and its own identity; the probe identity is shared."
  }
  assert {
    condition = (
      contains([for e in azurerm_container_app.agent["staff-assistant"].template[0].container[0].env : "${e.name}=${e.value}"], "TOP_K=3") &&
      !contains([for e in azurerm_container_app.agent["leave-planner"].template[0].container[0].env : e.name], "TOP_K") &&
      contains([for e in azurerm_container_app.agent["leave-planner"].template[0].container[0].env : "${e.name}=${e.value}"], "AZURE_CLIENT_ID=cccccccc-1111-0000-0000-000000000002") &&
      contains([for e in azurerm_container_app.agent["leave-planner"].template[0].container[0].env : "${e.name}=${e.value}"], "OTEL_SERVICE_NAME=leave-planner")
    )
    error_message = "Each agent has its own settings, AZURE_CLIENT_ID and service name."
  }
  assert {
    condition = (
      toset(keys(output.onboarding)) == toset(["staff-assistant", "leave-planner", "policy-helper"]) &&
      output.onboarding["leave-planner"].kind == "app" && output.onboarding["leave-planner"].callers[0].object_id == "cccccccc-1111-0000-0000-000000000001" &&
      output.onboarding["policy-helper"].kind == "foundry-project" && output.onboarding["policy-helper"].callers[0].name == "proj-agent-sta-help-dev" &&
      alltrue([for o in values(output.onboarding) : o.landing_zone == "sta" && o.owner_group == "grp-agent-sta-devs"])
    )
    error_message = "One onboarding file per agent (kind app or foundry-project), each with its own caller, all referencing the one landing zone and its owner."
  }
  assert {
    condition = (
      output.agents["leave-planner"].test_job_name == "caj-agent-sta-leave-test-dev" && output.agents["leave-planner"].runtime_active &&
      output.agents["policy-helper"].kind == "foundry" && output.agents["policy-helper"].test_job_name == null &&
      output.agents["policy-helper"].foundry.model_references == ["aiplz-gateway/gpt-5-mini"] && output.runtime_active
    )
    error_message = "The pipelines find each container agent's smoke job in the agents output; a Foundry agent has none."
  }
}

run "a_foundry_agent_limited_to_dev_is_not_in_prod" {
  command = plan

  variables {
    environment = "prod"
    agents = {
      staff-assistant = { kind = "container", code = "asst", models = ["gpt-5-mini", "text-embedding-3-small"] }
      policy-helper   = { kind = "foundry", code = "help", models = ["gpt-5-mini"], environments = ["dev"] }
    }
  }

  assert {
    condition     = toset(keys(output.onboarding)) == toset(["staff-assistant"]) && toset(keys(output.agents)) == toset(["staff-assistant"])
    error_message = "An agent exists only in its environments."
  }
}

run "a_container_agent_runs_in_every_environment" {
  command = plan

  variables {
    agents = { staff-assistant = { kind = "container", code = "asst", models = ["gpt-5-mini"], environments = ["dev"] } }
  }

  expect_failures = [var.agents]
}

# The PHI boundary (ADR-052): PHI and non-PHI agents never share a landing zone, in either direction.
run "a_phi_agent_is_refused_in_a_non_phi_landing_zone" {
  command = plan

  variables {
    agents = {
      staff-assistant = { kind = "container", code = "asst", models = ["gpt-5-mini"] }
      ward-notes      = { kind = "container", code = "notes", models = ["gpt-5-mini"], data_classification = "highly_confidential" }
    }
  }

  expect_failures = [var.agents]
}

run "a_non_phi_agent_is_refused_in_a_phi_landing_zone" {
  command = plan

  variables {
    data_boundary = "phi"
  }

  expect_failures = [var.agents]
}

run "a_phi_landing_zone_holds_phi_agents" {
  command = plan

  variables {
    data_boundary = "phi"
    agents        = { ward-notes = { kind = "container", code = "notes", models = ["gpt-5-mini"], data_classification = "highly_confidential" } }
    images        = {}
  }

  override_module {
    target = module.landing_zone
    outputs = {
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-agent-sta-dev-eus2"
      agents = {
        ward-notes = {
          kind      = "container", code = "notes", principal_id = "eeeeeeee-0000-0000-0000-000000000001", identity_name = "id-agent-sta-notes-dev-eus2", foundry = null
          container = { identity_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-agent-sta-notes-dev-eus2", client_id = "eeeeeeee-0000-0000-0000-000000000002", container_app_name = "ca-agent-sta-notes-dev", test_job_name = "caj-agent-sta-notes-test-dev", gateway_key_secret_uri = "https://kvagentstadevabcde.vault.azure.net/secrets/aiplz-gateway-key-ward-notes" }
        }
      }
      resource_group_name = "rg-agent-sta-dev-eus2"
      telemetry_env       = {}
      foundry             = null
    }
  }

  assert {
    condition     = output.landing_zone_attachment.data_boundary == "phi" && output.onboarding["ward-notes"].data_protection.data_classification == "highly_confidential"
    error_message = "A phi landing zone attaches as phi and holds highly_confidential agents."
  }
}

run "settings_never_replace_shared_settings_or_carry_secrets" {
  command = plan

  variables {
    agents = { staff-assistant = { kind = "container", code = "asst", models = ["gpt-5-mini"], settings = { GATEWAY_URL = "https://example.org" } } }
  }

  expect_failures = [var.agents]
}

run "settings_name_no_secret" {
  command = plan

  variables {
    agents = { staff-assistant = { kind = "container", code = "asst", models = ["gpt-5-mini"], settings = { API_KEY = "x" } } }
  }

  expect_failures = [var.agents]
}

# ---------------------------------------------------------------------------------------------- Foundry agents (ADR-050)
run "no_foundry_agent_by_default" {
  command = plan

  assert {
    condition     = length(local.foundry_agents) == 0 && output.foundry == null && alltrue([for o in values(output.onboarding) : o.kind == "app"])
    error_message = "The workload has no Foundry agent unless one is listed in agents.tf."
  }
}

run "a_foundry_agent_gives_its_onboarding_values" {
  command = plan

  variables {
    foundry_allowed_ip_ranges = ["203.0.113.7/32"]
    agents = {
      staff-assistant         = { kind = "container", code = "asst", models = ["gpt-5-mini", "text-embedding-3-small"] }
      staff-assistant-foundry = { kind = "foundry", code = "fdry", models = ["gpt-5-mini"], environments = ["dev"] }
    }
  }

  override_module {
    target = module.landing_zone
    outputs = {
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-agent-sta-dev-eus2"
      agents = {
        staff-assistant = {
          kind      = "container", code = "asst", principal_id = "aaaaaaaa-0000-0000-0000-000000000001", identity_name = "id-agent-sta-asst-dev-eus2", foundry = null
          container = { identity_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-agent-sta-asst-dev-eus2", client_id = "aaaaaaaa-0000-0000-0000-000000000002", container_app_name = "ca-agent-sta-asst-dev", test_job_name = "caj-agent-sta-asst-test-dev", gateway_key_secret_uri = "https://kvagentstadevabcde.vault.azure.net/secrets/aiplz-gateway-key-staff-assistant" }
        }
        staff-assistant-foundry = {
          kind    = "foundry", code = "fdry", principal_id = "dddddddd-0000-0000-0000-000000000001", identity_name = "proj-agent-sta-fdry-dev", container = null
          foundry = { project_name = "proj-agent-sta-fdry-dev", model_references = ["aiplz-gateway/gpt-5-mini"] }
        }
      }
      resource_group_name = "rg-agent-sta-dev-eus2"
      telemetry_env       = {}
      foundry             = { account_name = "aif-agent-sta-dev-eus2-abcde", setup = "basic", stores = null }
    }
  }

  assert {
    condition = (
      output.onboarding["staff-assistant-foundry"].app == "staff-assistant-foundry" && output.onboarding["staff-assistant-foundry"].kind == "foundry-project" &&
      output.onboarding["staff-assistant-foundry"].callers[0].object_id == "dddddddd-0000-0000-0000-000000000001" &&
      output.onboarding["staff-assistant-foundry"].models == tolist(["gpt-5-mini"]) && !can(output.onboarding["staff-assistant-foundry"].network) &&
      output.onboarding["staff-assistant-foundry"].landing_zone == "sta"
    )
    error_message = "The Foundry agent's onboarding file: kind foundry-project, its project identity as caller, no network block, its landing zone named."
  }
}
