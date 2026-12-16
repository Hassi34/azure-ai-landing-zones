# Unit tests (mocked providers, plan only). Offline: make offline, then terraform init -backend=false && terraform test
# Each failing fixture under tests/fixtures/<case>/<env> breaks exactly one rule of onboarding/schema.json.

mock_provider "azurerm" {
  override_during = plan

  mock_data "azurerm_api_management" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-gw-dev-eus2/providers/Microsoft.ApiManagement/service/apim-aiplz-dev-eus2-abcde"
    }
  }
}

mock_provider "time" {
  override_during = plan
}

# The gateway key is read by an ephemeral resource, which mock providers cannot mock, so azapi is the real provider
# (as in AI Citadel's access-contract tests), configured with a made-up federated token for a made-up tenant and every
# other credential source off (no Azure CLI, no managed identity). Planning new azapi resources reads nothing from
# Azure, and the key read is deferred: the key regeneration's output is unknown at plan (override below), so the
# read's resource ID is too. Any token request would fail on the made-up tenant before reaching a subscription.
provider "azapi" {
  subscription_id            = "00000000-0000-0000-0000-000000000001"
  tenant_id                  = "00000000-0000-0000-0000-000000000002"
  client_id                  = "00000000-0000-0000-0000-000000000003"
  use_oidc                   = true
  oidc_token                 = "offline-unit-test"
  use_cli                    = false
  use_msi                    = false
  use_aks_workload_identity  = false
  skip_provider_registration = true
}

override_resource {
  target          = module.app[0].azapi_resource_action.regenerate_key
  override_during = apply
}

variables {
  subscription_id          = "00000000-0000-0000-0000-000000000001"
  tenant_id                = "00000000-0000-0000-0000-000000000002"
  environment              = "dev"
  onboarding_file          = "tests/fixtures/valid/dev/staff-assistant.yaml"
  model_deployments        = ["gpt-5-mini", "text-embedding-3-small"]
  global_model_deployments = ["gpt-5-mini"]
  deid_enabled             = false
  foundry_agents_enabled   = true
  usage_pipeline_enabled   = false
}

run "valid_file_attaches_the_app" {
  command = plan

  assert {
    condition     = output.offboarding == false && length(module.app) == 1 && output.fragment_name == "app-staff-assistant"
    error_message = "A valid file attaches the app and creates its fragment."
  }
  assert {
    condition     = output.kind == "app" && output.landing_zone == "sta"
    error_message = "Without a kind the file is an app, in the landing zone it names (attached by stacks/landing-zone, ADR-052)."
  }
  assert {
    condition     = output.fragment_xml == file("${path.module}/../../modules/app-onboarding/tests/fixtures/app-staff-assistant.xml")
    error_message = "YAML to fragment, end to end: the same golden file as the module test."
  }
  assert {
    condition     = output.data_protection.data_classification == "confidential" && output.data_protection.pii_mode == "anonymize" && length(output.data_protection.extra_categories) == 0 && output.data_protection.log_content
    error_message = "confidential data without a pii_mode gets anonymize, no extra categories and masked content logged (ADR-048)."
  }
  assert {
    condition     = data.azurerm_api_management.this.name == "apim-aiplz-dev-eus2-${module.naming.suffix}" && data.azurerm_api_management.this.resource_group_name == "rg-aiplz-gw-dev-eus2"
    error_message = "APIM comes from the naming module."
  }
}

run "data_protection_reaches_the_fragment" {
  command = plan

  variables {
    onboarding_file = "tests/fixtures/data-protection/dev/staff-assistant.yaml"
  }

  assert {
    condition     = output.fragment_xml == file("${path.module}/../../modules/app-onboarding/tests/fixtures/app-staff-assistant-detect.xml")
    error_message = "data_protection (detect, Age and Date, log_content false) to fragment, end to end: the module's detect golden file (ADR-048)."
  }
}

run "missing_file_is_an_offboarding" {
  command = plan

  variables {
    onboarding_file = "tests/fixtures/gone/dev/staff-assistant.yaml"
  }

  # The plan removes everything, with a warning.
  expect_failures = [check.offboarding]

  assert {
    condition     = output.offboarding && length(module.app) == 0 && length(terraform_data.onboarding_contract) == 0
    error_message = "A missing file plans the removal of the app's fragment."
  }
}

run "rejects_wrong_env" {
  command = plan
  variables { onboarding_file = "tests/fixtures/wrong-env/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_a_model_that_is_not_deployed" {
  command = plan
  variables { onboarding_file = "tests/fixtures/unknown-model/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_app_field_that_is_not_the_file_name" {
  command = plan
  variables { onboarding_file = "tests/fixtures/name-mismatch/dev/other-app.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_quoted_numbers" {
  command = plan
  variables { onboarding_file = "tests/fixtures/quoted-limit/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_unknown_keys" {
  command = plan
  variables { onboarding_file = "tests/fixtures/unknown-key/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_the_placeholder_object_id" {
  command = plan
  variables { onboarding_file = "tests/fixtures/placeholder-oid/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_uppercase_object_id" {
  command = plan
  variables { onboarding_file = "tests/fixtures/client-id-casing/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_non_synthetic_data" {
  command = plan
  variables { onboarding_file = "tests/fixtures/real-data/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_an_unknown_pii_mode" {
  command = plan
  variables { onboarding_file = "tests/fixtures/bad-pii-mode/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_an_extra_category_other_than_age_and_date" {
  command = plan
  variables { onboarding_file = "tests/fixtures/bad-extra-category/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_a_quoted_log_content" {
  command = plan
  variables { onboarding_file = "tests/fixtures/quoted-log-content/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

# ---------------------------------------------------------------------------------------------- data classification
# The classification decides the PII mode (ADR-048); the module's tests cover every pair, these run the YAML end to end.

run "public_data_defaults_to_block" {
  command = plan
  variables { onboarding_file = "tests/fixtures/classification-public/dev/staff-assistant.yaml" }

  assert {
    condition     = output.data_protection.pii_mode == "block" && strcontains(output.fragment_xml, "<set-variable name=\"data-classification\" value=\"public\" />")
    error_message = "public data without a pii_mode gets block, and the fragment carries the classification."
  }
}

run "general_data_defaults_to_block" {
  command = plan
  variables { onboarding_file = "tests/fixtures/classification-general/dev/staff-assistant.yaml" }

  assert {
    condition     = output.data_protection.pii_mode == "block" && output.data_protection.data_classification == "general"
    error_message = "general data without a pii_mode gets block."
  }
}

run "highly_confidential_data_defaults_to_off" {
  command = plan
  variables { onboarding_file = "tests/fixtures/classification-highly-confidential/dev/staff-assistant.yaml" }

  assert {
    condition     = output.data_protection.pii_mode == "off" && strcontains(output.fragment_xml, "<set-variable name=\"pii-mode\" value=\"off\" />")
    error_message = "highly_confidential data without a pii_mode gets off (clinical apps need the real values)."
  }
}

run "public_data_may_choose_anonymize" {
  command = plan
  variables { onboarding_file = "tests/fixtures/public-anonymize/dev/staff-assistant.yaml" }

  assert {
    condition     = output.data_protection.pii_mode == "anonymize" && length(module.app) == 1
    error_message = "public data may choose anonymize instead of its default block."
  }
}

run "highly_confidential_data_may_write_off_unquoted" {
  command = plan
  variables { onboarding_file = "tests/fixtures/highly-confidential-off/dev/staff-assistant.yaml" }

  assert {
    condition     = output.data_protection.pii_mode == "off" && length(module.app) == 1
    error_message = "An unquoted pii_mode: off (false to yamldecode) is the mode off, as the schema and CI read it."
  }
}

run "rejects_off_for_public_data" {
  command = plan
  variables { onboarding_file = "tests/fixtures/public-off/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_off_for_confidential_data" {
  command = plan
  variables { onboarding_file = "tests/fixtures/confidential-off/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_detect_in_prod_for_confidential_data" {
  command = plan
  variables {
    environment     = "prod"
    onboarding_file = "tests/fixtures/detect-prod-confidential/prod/staff-assistant.yaml"
  }
  expect_failures = [terraform_data.onboarding_contract]
}

run "allows_detect_in_prod_for_highly_confidential_data" {
  command = plan
  variables {
    environment     = "prod"
    onboarding_file = "tests/fixtures/detect-prod-highly-confidential/prod/staff-assistant.yaml"
  }

  assert {
    condition     = output.data_protection.pii_mode == "detect" && length(module.app) == 1
    error_message = "A highly_confidential app may use detect in prod (it may send the original text anyway)."
  }
}

run "rejects_a_file_without_data_protection" {
  command = plan
  variables { onboarding_file = "tests/fixtures/no-data-protection/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_data_protection_without_a_classification" {
  command = plan
  variables { onboarding_file = "tests/fixtures/no-classification/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_an_unknown_classification" {
  command = plan
  variables { onboarding_file = "tests/fixtures/unknown-classification/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "warns_when_phi_reaches_a_global_deployment" {
  command = plan
  variables { onboarding_file = "tests/fixtures/phi-on-global/dev/staff-assistant.yaml" }

  # A warning, not a refusal: the app is still attached (lab compromise "PHI apps on Global deployments").
  expect_failures = [check.phi_on_global_deployment]

  assert {
    condition     = length(module.app) == 1 && output.data_protection.pii_mode == "off"
    error_message = "A highly_confidential app on a Global deployment is attached, with a warning."
  }
}

run "rejects_a_global_deployment_that_is_not_deployed" {
  command = plan
  variables { global_model_deployments = ["gpt-4o"] }
  expect_failures = [var.global_model_deployments]
}

# ---------------------------------------------------------------------------------------------- detector (ADR-048)

run "rejects_the_deid_detector_where_the_service_is_off" {
  command = plan
  variables { onboarding_file = "tests/fixtures/deid-detector/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "deid_detector_where_the_service_is_on" {
  command = plan

  variables {
    onboarding_file = "tests/fixtures/deid-detector/dev/staff-assistant.yaml"
    deid_enabled    = true
  }

  assert {
    condition     = output.data_protection.detector == "deid" && strcontains(output.fragment_xml, "<set-variable name=\"pii-detector\" value=\"deid\" />")
    error_message = "With the service on, detector deid and its categories reach the fragment."
  }
}

run "rejects_deid_categories_with_the_language_detector" {
  command = plan
  variables { onboarding_file = "tests/fixtures/deid-categories-language/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_an_unknown_detector" {
  command = plan
  variables { onboarding_file = "tests/fixtures/bad-detector/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "warns_when_phi_is_masked_with_language_while_deid_is_available" {
  command = plan

  variables {
    onboarding_file = "tests/fixtures/phi-masked-with-language/dev/staff-assistant.yaml"
    deid_enabled    = true
  }

  # A warning: the app is attached with the language detector.
  expect_failures = [check.phi_masked_with_language]

  assert {
    condition     = length(module.app) == 1 && output.data_protection.detector == "language"
    error_message = "The app is attached; the check only warns."
  }
}

# ---------------------------------------------------------------------------------------------- kind (ADR-050)

run "foundry_project_gets_its_fragment_and_connection_and_no_network" {
  command = plan
  variables { onboarding_file = "tests/fixtures/foundry-project/dev/staff-assistant-foundry.yaml" }

  assert {
    condition     = output.fragment_xml == file("${path.module}/../../modules/app-onboarding/tests/fixtures/app-staff-assistant-foundry.xml")
    error_message = "YAML to fragment, end to end: the module's foundry-project golden file."
  }
  assert {
    condition     = output.kind == "foundry-project" && output.landing_zone == "sta" && length(module.app) == 1
    error_message = "A Foundry project names its landing zone (whose Foundry account holds it); nothing is attached for it."
  }
  assert {
    condition = (
      local.foundry_connection.project_id == "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.CognitiveServices/accounts/aif-agent-sta-dev-eus2-${module.naming.suffix}/projects/proj-agent-sta-fdry-dev" &&
      local.foundry_connection.name == "aiplz-gateway" &&
      local.foundry_connection.target == "https://apim-aiplz-dev-eus2-${module.naming.suffix}.azure-api.net/foundry/openai" &&
      local.foundry_connection.audience == "api://app-aigw-dev" &&
      local.foundry_connection.inference_api_version == "2024-10-21" &&
      local.key_vault_id == null && output.gateway_access.key_secret_id == null &&
      output.gateway_access.product == "aiplz-staff-assistant-foundry" && output.gateway_access.caller_kind == "foundry-project"
    )
    error_message = "A Foundry project's key goes to the gateway connection of its project, in its landing zone's Foundry account (ADR-053)."
  }
}

run "rejects_a_foundry_project_where_the_entrance_is_off" {
  command = plan
  variables {
    onboarding_file        = "tests/fixtures/foundry-project/dev/staff-assistant-foundry.yaml"
    foundry_agents_enabled = false
  }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_a_foundry_project_with_a_network_block" {
  command = plan
  variables { onboarding_file = "tests/fixtures/foundry-project-network/dev/staff-assistant-foundry.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_an_app_without_a_landing_zone" {
  command = plan
  variables { onboarding_file = "tests/fixtures/app-without-landing-zone/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_an_unknown_kind" {
  command = plan
  variables { onboarding_file = "tests/fixtures/bad-kind/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

# ---------------------------------------------------------------------------------------------- landing zone (ADR-052)
# An agent names its landing zone; the landing zone's own file and state (stacks/landing-zone) attach the network.

run "rejects_a_network_block_on_an_agent" {
  command = plan
  variables { onboarding_file = "tests/fixtures/agent-with-network/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_a_landing_zone_without_its_file" {
  command = plan
  variables { onboarding_file = "tests/fixtures/missing-landing-zone/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_a_landing_zone_that_is_not_a_workload_code" {
  command = plan
  variables { onboarding_file = "tests/fixtures/bad-landing-zone-name/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_an_owner_other_than_the_landing_zones" {
  command = plan
  variables { onboarding_file = "tests/fixtures/owner-mismatch/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

# The PHI boundary, both ways: highly_confidential agents only in a phi landing zone, every other classification only
# in a non-phi one.
run "rejects_phi_in_a_non_phi_landing_zone" {
  command = plan
  variables { onboarding_file = "tests/fixtures/phi-in-non-phi-landing-zone/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_non_phi_in_a_phi_landing_zone" {
  command = plan
  variables { onboarding_file = "tests/fixtures/non-phi-in-phi-landing-zone/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "phi_in_a_phi_landing_zone" {
  command = plan
  variables { onboarding_file = "tests/fixtures/classification-highly-confidential/dev/staff-assistant.yaml" }

  assert {
    condition     = length(module.app) == 1 && output.landing_zone == "sta" && output.data_protection.data_classification == "highly_confidential"
    error_message = "A highly_confidential agent joins a phi landing zone."
  }
}

run "rejects_a_foundry_project_without_a_landing_zone" {
  command = plan
  variables { onboarding_file = "tests/fixtures/foundry-project-without-landing-zone/dev/staff-assistant-foundry.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_a_foundry_project_whose_caller_is_not_its_project" {
  command = plan
  variables { onboarding_file = "tests/fixtures/foundry-project-caller-name/dev/staff-assistant-foundry.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_a_foundry_project_with_two_callers" {
  command = plan
  variables { onboarding_file = "tests/fixtures/foundry-project-two-callers/dev/staff-assistant-foundry.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

# ---------------------------------------------------------------------------------------------- gateway keys (ADR-053)

run "container_agent_key_goes_to_its_landing_zones_key_vault" {
  command = plan

  assert {
    condition = (
      local.key_vault_id == "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.KeyVault/vaults/kvagentstadev${module.naming.suffix}" &&
      local.foundry_connection == null &&
      output.gateway_access.product == "aiplz-staff-assistant" && output.gateway_access.subscription == "aiplz-staff-assistant" &&
      output.gateway_access.key_secret_id == "${local.key_vault_id}/secrets/aiplz-gateway-key-staff-assistant" &&
      output.gateway_access.key_header == "api-key" && output.gateway_access.key_generation == 1 && output.gateway_access.rotation_days == 60
    )
    error_message = "A container agent's key goes to aiplz-gateway-key-<app> in its landing zone's Key Vault (ADR-053)."
  }
}

run "key_generation_rolls_the_key" {
  command = plan
  variables { onboarding_file = "tests/fixtures/key-generation/dev/staff-assistant.yaml" }

  assert {
    condition     = output.gateway_access.key_generation == 2 && output.fragment_xml == file("${path.module}/../../modules/app-onboarding/tests/fixtures/app-staff-assistant.xml")
    error_message = "key_generation reaches the key roll and changes nothing else."
  }
}

run "rejects_a_quoted_key_generation" {
  command = plan
  variables { onboarding_file = "tests/fixtures/quoted-key-generation/dev/staff-assistant.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_a_foundry_project_across_the_phi_boundary" {
  command = plan
  variables { onboarding_file = "tests/fixtures/foundry-project-phi-boundary/dev/staff-assistant-foundry.yaml" }
  expect_failures = [terraform_data.onboarding_contract]
}

# Two agents of one workload name one landing zone (tests/fixtures/two-agents-one-landing-zone/dev). Each agent state
# holds its fragment only; stacks/landing-zone attaches landing-zones/sta.yaml once (its test
# two_agents_in_one_landing_zone_get_one_peering), so the two agents share one pair of peerings and one DNS link.
run "two_agents_one_landing_zone_first_agent" {
  command = plan
  variables { onboarding_file = "tests/fixtures/two-agents-one-landing-zone/dev/staff-assistant.yaml" }

  assert {
    condition     = length(module.app) == 1 && output.landing_zone == "sta" && output.fragment_name == "app-staff-assistant"
    error_message = "The first agent gets its fragment and names landing zone sta."
  }
}

run "two_agents_one_landing_zone_second_agent" {
  command = plan
  variables { onboarding_file = "tests/fixtures/two-agents-one-landing-zone/dev/leave-helper.yaml" }

  assert {
    condition     = length(module.app) == 1 && output.landing_zone == "sta" && output.fragment_name == "app-leave-helper"
    error_message = "The second agent gets its own fragment and names the same landing zone, with no network of its own."
  }
}

# The usage pipeline (aiplz-platform ADR-051): the same usage event as stacks/apis, before the model refusal.
run "usage_pipeline_on_adds_the_refusal_event" {
  command = plan

  variables {
    usage_pipeline_enabled = true
  }

  assert {
    condition     = local.usage_event == file("${path.module}/../../modules/app-onboarding/tests/fixtures/usage-event.xml")
    error_message = "The stack renders the usage event exactly as stacks/apis does (modules/app-onboarding/tests/fixtures/usage-event.xml)."
  }
}

run "usage_pipeline_off_no_event" {
  command = plan

  assert {
    condition     = local.usage_event == ""
    error_message = "Off (the lab's default): the app fragment carries no usage event."
  }
}
