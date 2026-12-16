# The root against the REAL template module (aiplz-platform modules/agent-landing-zone, via `make offline`), mocked
# azurerm, plan only: proves the inputs this repository passes are accepted by the template's interface and
# validations, that the template's resources follow the runtime switch, and that several agents share one landing
# zone (aiplz-platform ADR-052).

mock_provider "azapi" {}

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
      connection_string = "InstrumentationKey=00000000-0000-0000-0000-00000000000a"
    }
  }
}

variables {
  subscription_id             = "00000000-0000-0000-0000-000000000001"
  tenant_id                   = "00000000-0000-0000-0000-000000000002"
  name_suffix                 = "abcde"
  gateway_config_principal_id = "cccccccc-0000-0000-0000-000000000001"
  images                      = { staff-assistant = "cragentstaabcde.azurecr.io/staff-assistant@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef" }
}

run "dev_values_are_accepted_by_the_template" {
  command = plan

  variables {
    environment     = "dev"
    runtime_enabled = true

    address_space                 = "10.60.4.0/22"
    subnet_container_apps_cidr    = "10.60.4.0/26"
    subnet_private_endpoints_cidr = "10.60.4.64/27"
    gateway_subnet_cidr           = "10.60.0.64/26"
  }

  assert {
    condition     = module.landing_zone.resource_group_name == "rg-agent-sta-dev-eus2" && module.landing_zone.vnet_name == "vnet-agent-sta-dev-eus2"
    error_message = "The template must build the dev landing zone in rg-agent-sta-dev-eus2 (data.py NET)."
  }
  assert {
    condition     = length(azurerm_container_app.agent) == 1 && length(azurerm_container_app_job.smoke) == 1
    error_message = "With the runtime on and an image, the agent's app and job are planned."
  }
  assert {
    condition     = azurerm_container_app.agent["staff-assistant"].name == "ca-agent-sta-asst-dev" && module.landing_zone.agents["staff-assistant"].identity_name == "id-agent-sta-asst-dev-eus2"
    error_message = "The template names the agent's identity as the root names its app: workload code and agent code agree."
  }
  assert {
    condition = (
      nonsensitive(module.landing_zone.telemetry_env)["ENABLE_SENSITIVE_DATA"] == "false" &&
      nonsensitive(module.landing_zone.telemetry_env)["APPLICATIONINSIGHTS_CONNECTION_STRING"] == "InstrumentationKey=00000000-0000-0000-0000-00000000000a" &&
      nonsensitive(module.landing_zone.telemetry_env)["OTEL_RESOURCE_ATTRIBUTES"] == "deployment.environment=dev,service.namespace=agent-sta"
    )
    error_message = "The template builds the telemetry contract from the platform App Insights this root looks up (aiplz-platform ADR-049)."
  }
  assert {
    condition = alltrue([
      for c in [azurerm_container_app.agent["staff-assistant"].template[0].container[0], azurerm_container_app_job.smoke["staff-assistant"].template[0].container[0]] :
      length(setsubtract(keys(nonsensitive(module.landing_zone.telemetry_env)), nonsensitive([for e in c.env : e.name]))) == 0
    ])
    error_message = "The app and the smoke job both set every variable of the telemetry contract."
  }
}

run "prod_values_are_accepted_by_the_template" {
  command = plan

  variables {
    environment     = "prod"
    runtime_enabled = false

    address_space                 = "10.60.20.0/22"
    subnet_container_apps_cidr    = "10.60.20.0/26"
    subnet_private_endpoints_cidr = "10.60.20.64/27"
    gateway_subnet_cidr           = "10.60.16.64/26"
  }

  assert {
    condition     = module.landing_zone.vnet_name == "vnet-agent-sta-prod-eus2" && module.landing_zone.container_app_environment_id == null
    error_message = "With the runtime off the template keeps the VNet and drops the Container Apps environment."
  }
  assert {
    condition     = length(azurerm_container_app.agent) == 0
    error_message = "With the runtime off there is no app."
  }
}

run "foundry_agent_reaches_the_gateway_entrance" {
  command = plan

  variables {
    environment               = "dev"
    runtime_enabled           = false
    foundry_allowed_ip_ranges = ["203.0.113.7/32"]
    agents = {
      staff-assistant         = { kind = "container", code = "asst", models = ["gpt-5-mini", "text-embedding-3-small"] }
      staff-assistant-foundry = { kind = "foundry", code = "fdry", models = ["gpt-5-mini"], environments = ["dev"] }
    }

    address_space                 = "10.60.4.0/22"
    subnet_container_apps_cidr    = "10.60.4.0/26"
    subnet_private_endpoints_cidr = "10.60.4.64/27"
    gateway_subnet_cidr           = "10.60.0.64/26"
  }

  assert {
    condition = (
      output.agents["staff-assistant-foundry"].foundry.connection_name == "aiplz-gateway" &&
      output.agents["staff-assistant-foundry"].foundry.model_references == ["aiplz-gateway/gpt-5-mini"] &&
      output.agents["staff-assistant-foundry"].gateway_key_secret_uri == null &&
      output.agents["staff-assistant-foundry"].foundry.project_name == "proj-agent-sta-fdry-dev" && output.foundry.setup == "basic"
    )
    error_message = "The Foundry agent's project uses its gateway connection (created by its onboarding state, ADR-053) and the agent's models; it has no Key Vault secret."
  }
}

run "foundry_standard_setup_is_accepted_by_the_template" {
  command = plan

  variables {
    environment               = "prod"
    runtime_enabled           = false
    foundry_setup             = "standard"
    foundry_allowed_ip_ranges = ["203.0.113.7/32"]
    agents = {
      staff-assistant         = { kind = "container", code = "asst", models = ["gpt-5-mini", "text-embedding-3-small"] }
      staff-assistant-foundry = { kind = "foundry", code = "fdry", models = ["gpt-5-mini"] }
    }

    address_space                 = "10.60.20.0/22"
    subnet_container_apps_cidr    = "10.60.20.0/26"
    subnet_private_endpoints_cidr = "10.60.20.64/27"
    gateway_subnet_cidr           = "10.60.16.64/26"
  }

  assert {
    condition     = output.foundry.setup == "standard" && output.foundry.account_name == "aif-agent-sta-prod-eus2-abcde"
    error_message = "The standard setup is a template option the team switches on."
  }
}

# Two container agents and a Foundry agent through the real template: one landing zone, an identity or a project per
# agent, the names of the root and of the template in step (aiplz-platform ADR-052).
run "two_container_agents_and_a_foundry_agent_through_the_template" {
  command = plan

  variables {
    environment               = "dev"
    runtime_enabled           = true
    foundry_allowed_ip_ranges = ["203.0.113.7/32"]
    agents = {
      staff-assistant = { kind = "container", code = "asst", models = ["gpt-5-mini", "text-embedding-3-small"], settings = { TOP_K = "3" } }
      leave-planner   = { kind = "container", code = "leave", models = ["gpt-5-mini"] }
      policy-helper   = { kind = "foundry", code = "help", models = ["gpt-5-mini"], environments = ["dev"] }
    }
    images = {
      staff-assistant = "cragentstaabcde.azurecr.io/staff-assistant@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
      leave-planner   = "cragentstaabcde.azurecr.io/leave-planner@sha256:fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210"
    }

    address_space                 = "10.60.4.0/22"
    subnet_container_apps_cidr    = "10.60.4.0/26"
    subnet_private_endpoints_cidr = "10.60.4.64/27"
    gateway_subnet_cidr           = "10.60.0.64/26"
  }

  assert {
    condition = (
      module.landing_zone.vnet_name == "vnet-agent-sta-dev-eus2" &&
      toset(keys(azurerm_container_app.agent)) == toset(["staff-assistant", "leave-planner"]) &&
      azurerm_container_app.agent["leave-planner"].name == module.landing_zone.agents["leave-planner"].container.container_app_name &&
      azurerm_container_app_job.smoke["leave-planner"].name == module.landing_zone.agents["leave-planner"].container.test_job_name &&
      module.landing_zone.agents["leave-planner"].identity_name == "id-agent-sta-leave-dev-eus2" &&
      module.landing_zone.agents["policy-helper"].foundry.project_name == "proj-agent-sta-help-dev" &&
      module.landing_zone.foundry.account_name == "aif-agent-sta-dev-eus2-abcde"
    )
    error_message = "One landing zone for three agents: two apps and jobs named as the template names their identities, one Foundry project in the landing zone's Foundry resource."
  }
  assert {
    condition     = output.landing_zone_attachment.landing_zone == "sta" && length(output.onboarding) == 3 && alltrue([for o in values(output.onboarding) : o.landing_zone == "sta"])
    error_message = "One landing-zone attachment (one peering) and one onboarding file per agent."
  }
}
