# Unit tests (mocked providers, plan only). Offline: make offline, then terraform init -backend=false && terraform test
# Golden files (tests/fixtures/*.xml) hold the exact policy XML. A failure means the generated policy changed: review
# the diff and update the golden file only if the change is intended (ADR-041).

mock_provider "azurerm" {
  override_during = plan

  mock_data "azurerm_api_management" {
    defaults = {
      id                  = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-gw-dev-eus2/providers/Microsoft.ApiManagement/service/apim-aiplz-dev-eus2-abcde"
      name                = "apim-aiplz-dev-eus2-abcde"
      resource_group_name = "rg-aiplz-gw-dev-eus2"
      gateway_url         = "https://apim-aiplz-dev-eus2-abcde.azure-api.net"
    }
  }
  mock_data "azurerm_cognitive_account" {
    defaults = {
      endpoint = "https://aif-aiplz-dev-eus2-abcde.cognitiveservices.azure.com/"
    }
  }
}

mock_provider "azapi" {
  override_during = plan

  mock_data "azapi_resource_list" {
    defaults = {
      output = {
        names = ["aiplz-env", "aiplz-tenant-id", "aiplz-gateway-app-client-id", "aiplz-gateway-audience", "app-staff-assistant", "app-ward-rota", "app-staff-assistant-foundry", "appi-logger", "usage-eventhub-logger", "aiplz-staff-assistant", "aiplz-ward-rota", "aiplz-staff-assistant-foundry"]
      }
    }
  }
}

# APIM before the platform's usage pipeline exists: no usage-eventhub-logger.
mock_provider "azapi" {
  alias           = "without_usage_logger"
  override_during = plan

  mock_data "azapi_resource_list" {
    defaults = {
      output = {
        names = ["aiplz-env", "aiplz-tenant-id", "aiplz-gateway-app-client-id", "aiplz-gateway-audience", "app-staff-assistant", "app-ward-rota", "appi-logger", "aiplz-staff-assistant", "aiplz-ward-rota"]
      }
    }
  }
}

variables {
  subscription_id        = "00000000-0000-0000-0000-000000000001"
  tenant_id              = "00000000-0000-0000-0000-000000000002"
  environment            = "dev"
  onboarding_dir         = "tests/fixtures/two-apps/dev"
  model_deployments      = ["gpt-5-mini", "text-embedding-3-small"]
  deid_enabled           = false
  foundry_agents_enabled = true
  usage_pipeline_enabled = false
  private_source_ranges  = ["10.60.0.0/20"]
}

run "registry_lists_exactly_the_yaml_files_present" {
  command = plan

  assert {
    condition     = jsonencode(output.registered_apps) == jsonencode(["staff-assistant", "ward-rota"])
    error_message = "The registry holds one entry per onboarding/<env>/*.yaml file, sorted; .yml, .md and .gitkeep files and the landing-zones/ folder (ADR-052) are ignored."
  }
  assert {
    condition     = local.callers_registries["azure-openai"] == "<!-- Caller registry (aiplz-callers): one fragment per onboarding/<env>/<app>.yaml, each owned by its own stacks/onboarding state. -->\n<include-fragment fragment-id=\"app-staff-assistant\" />\n<include-fragment fragment-id=\"app-ward-rota\" />"
    error_message = "One include-fragment per present file and nothing else."
  }
  assert {
    condition     = output.api_policy_xml == file("${path.module}/tests/fixtures/api-policy-two-apps.xml")
    error_message = "The API policy changed (tests/fixtures/api-policy-two-apps.xml)."
  }
}

run "no_onboarding_file_means_no_caller_gets_in" {
  command = plan

  variables {
    onboarding_dir = "tests/fixtures/no-apps/dev"
  }

  # The empty registry is allowed but warned about (check block).
  expect_failures = [check.someone_is_onboarded]

  assert {
    condition     = length(output.registered_apps) == 0 && output.api_policy_xml == file("${path.module}/tests/fixtures/api-policy-no-apps.xml")
    error_message = "An empty registry renders no include, so every caller gets 403 caller_not_onboarded (tests/fixtures/api-policy-no-apps.xml)."
  }
}

run "shared_fragments_backends_and_api" {
  command = plan

  assert {
    condition     = jsonencode(output.shared_fragments) == jsonencode(["aiplz-content-safety", "aiplz-errors", "aiplz-pii-anonymize", "aiplz-pii-restore", "aiplz-strip-headers", "aiplz-token-metrics", "aiplz-validate-token"])
    error_message = "Seven shared fragments: token validation, PII anonymise and restore, content safety, token metrics, header stripping, uniform errors."
  }
  assert {
    condition     = module.shared_fragment["aiplz-content-safety"].xml == file("${path.module}/tests/fixtures/aiplz-content-safety.xml")
    error_message = "The content safety fragment changed (tests/fixtures/aiplz-content-safety.xml)."
  }
  assert {
    condition     = module.shared_fragment["aiplz-pii-anonymize"].xml == file("${path.module}/tests/fixtures/aiplz-pii-anonymize.xml")
    error_message = "The PII step changed (tests/fixtures/aiplz-pii-anonymize.xml, ADR-048)."
  }
  assert {
    condition     = module.shared_fragment["aiplz-pii-restore"].xml == file("${path.module}/tests/fixtures/aiplz-pii-restore.xml")
    error_message = "The restore fragment changed (tests/fixtures/aiplz-pii-restore.xml, ADR-048)."
  }
  assert {
    condition = (
      jsonencode(output.backends) == jsonencode(["foundry-content-safety", "foundry-openai"]) &&
      local.backends["foundry-openai"].url == "https://aif-aiplz-dev-eus2-abcde.cognitiveservices.azure.com/openai" &&
      local.backends["foundry-content-safety"].url == "https://aif-aiplz-dev-eus2-abcde.cognitiveservices.azure.com"
    )
    error_message = "OpenAI backend = <account endpoint>/openai; Content Safety backend = the account endpoint."
  }
  assert {
    condition     = local.backends["foundry-openai"].circuit_breaker != null && local.backends["foundry-content-safety"].circuit_breaker == null
    error_message = "Only the OpenAI backend has a circuit breaker."
  }
  assert {
    condition     = data.azurerm_api_management.this.name == local.names.apim && data.azurerm_cognitive_account.foundry.name == local.names.foundry_account
    error_message = "APIM and the Foundry account are found by their naming-module names."
  }
}

# The order the design asks for (ADR-048): nothing reads the message text before the PII step, and the restore runs
# after the masked completion trace and before the headers are stripped.
run "policy_order" {
  command = plan

  assert {
    condition = can(regex(join(".*", ["(?s)",
      "<inbound>", "<base />",
      "<set-variable name=\"aiplz-entrance\" value=\"private\" />",
      "<set-variable name=\"aiplz-private-source\"",
      "private_access_only",
      "fragment-id=\"aiplz-validate-token\"",
      "fragment-id=\"app-staff-assistant\"", "fragment-id=\"app-ward-rota\"",
      "caller_not_onboarded",
      "fragment-id=\"aiplz-pii-anonymize\"",
      "fragment-id=\"aiplz-content-safety\"",
      "<set-backend-service ",
      "fragment-id=\"aiplz-token-metrics\"",
      "<outbound>", "<base />",
      "fragment-id=\"aiplz-pii-restore\"",
      "fragment-id=\"aiplz-strip-headers\"",
      "<on-error>", "<base />",
      "fragment-id=\"aiplz-errors\"",
    ]), output.api_policy_xml))
    error_message = "API policy order: entrance, private sources only, token, registry (model allow-list and token limit in each app fragment), caller check, PII step, content safety, backend, token metrics; outbound restore before header stripping; uniform errors in on-error."
  }
  assert {
    condition = can(regex(join(".*", ["(?s)",
      "name=\"pii-operation\"",
      "streaming_not_supported",
      "name=\"pii-segments\"",
      "pii_check_too_large",
      "<send-request ",
      "pii_check_unavailable",
      "name=\"pii-mapping\"",
      "<emit-metric ",
      "name=\"pii-masked-body\"",
      "<trace source=\"aiplz-content\"",
      "pii_blocked",
      "<set-body>@\\(context.Variables.GetValueOrDefault<string>\\(\"pii-masked-body\"",
    ]), module.shared_fragment["aiplz-pii-anonymize"].xml))
    error_message = "PII step order: streaming refused before any call, size check before Language, fail closed before masking, metric and masked prompt trace before the block refusal and before the masked body is forwarded."
  }
  assert {
    condition     = can(regex("<trace source=\"aiplz-content\"(?s:.*)<metadata name=\"direction\" value=\"completion\" />(?s:.*)<set-body>", module.shared_fragment["aiplz-pii-restore"].xml))
    error_message = "The masked completion is traced before the placeholders are restored."
  }
  assert {
    condition = alltrue([
      strcontains(module.shared_fragment["aiplz-errors"].xml, "if (stage == \"pii\") { return \"pii_check_unavailable\"; }"),
      strcontains(module.shared_fragment["aiplz-errors"].xml, "{\"error\": {\"code\": \"pii_check_unavailable\""),
    ])
    error_message = "A failure inside the PII step reaches on-error as 503 pii_check_unavailable (fail closed, uniform body)."
  }
}

run "pii_detection_and_logging_contract" {
  command = plan

  assert {
    condition     = length(data.azapi_resource.deid) == 0 && !strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "deid.azure.com")
    error_message = "Without the de-identification service the PII step never calls it; an app set to it is refused (fail closed, ADR-048)."
  }

  assert {
    condition = alltrue([
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "<set-url>https://aif-aiplz-dev-eus2-abcde.cognitiveservices.azure.com/language/:analyze-text?api-version=2026-05-01</set-url>"),
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "<authentication-managed-identity resource=\"https://cognitiveservices.azure.com\" />"),
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "\"Person,PhoneNumber,Email,Address,USSocialSecurityNumber,USMedicareBeneficiaryId,IPAddress\""),
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "[\"domain\"] = \"none\""),
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "[\"loggingOptOut\"] = true"),
    ])
    error_message = "Language PII on the Foundry account's own host with APIM's identity, domain none, the default categories, logging opted out."
  }
  assert {
    condition     = strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, local.api.embeddings_url_template) && contains([for o in output.operations : o.path], local.api.embeddings_url_template)
    error_message = "The PII step matches the embeddings operation's URL template of the vendored spec."
  }
  assert {
    condition     = local.diagnostic.verbosity == "information" && local.diagnostic.sampling_percentage == 100
    error_message = "The diagnostic lets information traces (the masked content traces) reach App Insights."
  }
  assert {
    condition     = !strcontains(output.api_policy_xml, "GatewayLlmLogs") && !strcontains(join("", [for f in module.shared_fragment : f.xml]), "llm-log")
    error_message = "No LLM message logging anywhere: only the masked prompt and completion, through the trace policy (ADR-040)."
  }
  assert {
    condition = alltrue([
      for f in ["aiplz-pii-anonymize", "aiplz-pii-restore"] :
      strcontains(module.shared_fragment[f].xml, "<metadata name=\"data_classification\" value=\"@(context.Variables.GetValueOrDefault<string>(\"data-classification\", \"unknown\"))\" />")
    ])
    error_message = "Both content traces carry the app's data classification, so calls can be audited by class (ADR-048)."
  }
  assert {
    # emit-metric allows five custom dimensions: app, env, label, mode and classification use them all.
    condition = alltrue([
      for m in regexall("(?s)<emit-metric .*?</emit-metric>", module.shared_fragment["aiplz-pii-anonymize"].xml) :
      length(regexall("<dimension ", m)) == 5 && strcontains(m, "<dimension name=\"classification\" ")
    ]) && length(regexall("<emit-metric ", module.shared_fragment["aiplz-pii-anonymize"].xml)) > 0
    error_message = "Each PII Entities metric has the classification as its fifth (and last allowed) dimension."
  }
}

run "least_exposure_two_operations_only" {
  command = plan

  assert {
    condition = toset([for o in output.operations : "${o.method} ${o.path}"]) == toset([
      "POST /deployments/{deployment-id}/chat/completions",
      "POST /deployments/{deployment-id}/embeddings",
    ])
    error_message = "Only chat completions and embeddings are published (ADR-039)."
  }
  assert {
    condition     = jsondecode(file(local.openapi_path)).info.version == "2024-10-21"
    error_message = "The vendored contract is the 2024-10-21 GA version."
  }
  assert {
    condition     = contains([for o in output.operations : o.path], local.api.chat_url_template) && strcontains(module.shared_fragment["aiplz-content-safety"].xml, local.api.chat_url_template)
    error_message = "The content safety fragment matches the chat operation's URL template of the vendored spec."
  }
}

run "rejects_an_object_id_in_two_files" {
  command = plan

  variables {
    onboarding_dir = "tests/fixtures/duplicate-oid/dev"
  }

  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_a_file_for_another_environment" {
  command = plan

  variables {
    onboarding_dir = "tests/fixtures/wrong-env/dev"
  }

  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_a_model_that_is_not_deployed" {
  command = plan

  variables {
    onboarding_dir = "tests/fixtures/unknown-model/dev"
  }

  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_another_environments_folder" {
  command = plan

  variables {
    environment = "prod"
  }

  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_content_safety_threshold_outside_the_scale" {
  command = plan

  variables {
    content_safety = { categories = { Hate = 3 } }
  }

  expect_failures = [var.content_safety]
}

# The optional de-identification detector (ADR-048): the PII step gains one Tag call for apps with detector deid.
run "deid_detector_golden_fragment" {
  command = plan

  variables {
    deid_enabled = true
  }

  override_data {
    target = data.azapi_resource.deid[0]
    values = { output = { properties = { serviceUrl = "https://abcdefghijk.api.eastus2.deid.azure.com" } } }
  }

  assert {
    condition     = module.shared_fragment["aiplz-pii-anonymize"].xml == file("${path.module}/tests/fixtures/aiplz-pii-anonymize-deid.xml")
    error_message = "The PII step with the de-identification detector changed (tests/fixtures/aiplz-pii-anonymize-deid.xml)."
  }
  assert {
    condition     = endswith(data.azapi_resource.deid[0].resource_id, "/resourceGroups/rg-aiplz-ai-dev-eus2/providers/Microsoft.HealthDataAIServices/deidServices/deid-aiplz-dev-eus2")
    error_message = "The service is found by its name in the AI services resource group."
  }
  assert {
    condition = alltrue([
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "<set-url>https://abcdefghijk.api.eastus2.deid.azure.com/deid?api-version=2024-11-15</set-url>"),
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "<authentication-managed-identity resource=\"https://deid.azure.com\" />"),
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "[\"operation\"] = \"Tag\""),
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "SelectToken(\"offset.utf16\")"),
      module.shared_fragment["aiplz-pii-restore"].xml == file("${path.module}/tests/fixtures/aiplz-pii-restore.xml"),
    ])
    error_message = "One Tag call to the service URL with APIM's identity (scope https://deid.azure.com), UTF-16 offsets; the restore is the same for both detectors."
  }
}

run "rejects_a_deid_service_url_that_is_not_one" {
  command = plan

  variables {
    deid_enabled = true
  }

  override_data {
    target = data.azapi_resource.deid[0]
    values = { output = { properties = { serviceUrl = "http://deid.example.com" } } }
  }

  expect_failures = [data.azapi_resource.deid[0]]
}

# ---------------------------------------------------------------------------------------------- the two entrances (ADR-050)
# The private API refuses the internet even with the gateway's public access on; the Foundry entrance admits Foundry
# projects only. One template and the same fragments serve both.

run "two_entrances_share_one_template" {
  command = plan

  variables {
    onboarding_dir = "tests/fixtures/with-foundry/dev"
  }

  assert {
    condition = (
      toset(keys(local.apis)) == toset(["azure-openai", "azure-openai-foundry"]) &&
      local.apis["azure-openai"].path == "openai" && local.apis["azure-openai-foundry"].path == "foundry/openai" &&
      length(module.api) == 2 &&
      output.foundry_connection_target == "https://apim-aiplz-dev-eus2-abcde.azure-api.net/foundry/openai"
    )
    error_message = "With foundry_agents_enabled: azure-openai at /openai and azure-openai-foundry at /foundry/openai; the connection target is the gateway URL plus /foundry/openai."
  }
  assert {
    condition     = output.foundry_api_policy_xml == file("${path.module}/tests/fixtures/api-policy-foundry.xml")
    error_message = "The Foundry entrance's policy changed (tests/fixtures/api-policy-foundry.xml)."
  }
  assert {
    condition = (
      local.callers_registries["azure-openai"] == "<!-- Caller registry (aiplz-callers): one fragment per onboarding/<env>/<app>.yaml, each owned by its own stacks/onboarding state. -->\n<include-fragment fragment-id=\"app-staff-assistant\" />" &&
      local.callers_registries["azure-openai-foundry"] == "<!-- Caller registry (aiplz-callers): one fragment per onboarding/<env>/<app>.yaml, each owned by its own stacks/onboarding state. -->\n<include-fragment fragment-id=\"app-staff-assistant-foundry\" />"
    )
    error_message = "Each registry lists the files of its own kind: apps on /openai, Foundry projects on /foundry/openai."
  }
  assert {
    condition = (
      strcontains(output.api_policy_xml, "return (value >= 171704320 && value <= 171708415);") &&
      strcontains(output.api_policy_xml, "context.Request.PrivateEndpointConnection != null") &&
      strcontains(output.api_policy_xml, "{\"error\": {\"code\": \"private_access_only\"") &&
      !strcontains(output.foundry_api_policy_xml, "aiplz-private-source")
    )
    error_message = "The private API admits its private endpoint and 10.60.0.0/20 (10.60.0.0-10.60.15.255) only, others get 403 private_access_only; the Foundry entrance has no source rule (token and key only)."
  }
  assert {
    condition = (
      strcontains(output.api_policy_xml, "GetValueOrDefault<string>(\"caller-kind\", \"\") != \"app\"") &&
      strcontains(output.foundry_api_policy_xml, "<set-variable name=\"aiplz-entrance\" value=\"foundry\" />") &&
      strcontains(output.foundry_api_policy_xml, "GetValueOrDefault<string>(\"caller-kind\", \"\") != \"foundry-project\"")
    )
    error_message = "Each API admits only callers of its onboarding kind (403 caller_not_onboarded otherwise)."
  }
  assert {
    condition = alltrue([
      for f in ["aiplz-pii-anonymize", "aiplz-content-safety", "aiplz-pii-restore", "aiplz-token-metrics", "aiplz-errors"] :
      strcontains(output.api_policy_xml, "fragment-id=\"${f}\"") && strcontains(output.foundry_api_policy_xml, "fragment-id=\"${f}\"")
    ])
    error_message = "Both entrances run the same pipeline: PII step, content safety, token metrics, restore, uniform errors."
  }
}

# ADR-053: each onboarded agent's product opens the API of its kind only; the key never reaches the backend.
run "gateway_keys_open_one_entrance_each" {
  command = plan

  variables {
    onboarding_dir = "tests/fixtures/with-foundry/dev"
  }

  assert {
    condition = (
      toset(keys(azurerm_api_management_product_api.gateway_access)) == toset(["staff-assistant", "staff-assistant-foundry"]) &&
      azurerm_api_management_product_api.gateway_access["staff-assistant"].product_id == "aiplz-staff-assistant" &&
      azurerm_api_management_product_api.gateway_access["staff-assistant"].api_name == "azure-openai" &&
      azurerm_api_management_product_api.gateway_access["staff-assistant-foundry"].product_id == "aiplz-staff-assistant-foundry" &&
      azurerm_api_management_product_api.gateway_access["staff-assistant-foundry"].api_name == "azure-openai-foundry"
    )
    error_message = "A container agent's product opens /openai, a Foundry project's /foundry/openai, and nothing else."
  }
  assert {
    condition = (
      azapi_resource_action.all_access_subscription[0].resource_id == "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-gw-dev-eus2/providers/Microsoft.ApiManagement/service/apim-aiplz-dev-eus2-abcde/subscriptions/master" &&
      azapi_resource_action.all_access_subscription[0].method == "PATCH" &&
      azapi_resource_action.all_access_subscription[0].headers == tomap({ "If-Match" = "*" }) &&
      keys(azapi_resource_action.all_access_subscription[0].body) == ["properties"] &&
      keys(azapi_resource_action.all_access_subscription[0].body.properties) == ["state"] &&
      azapi_resource_action.all_access_subscription[0].body.properties.state == "suspended"
    )
    error_message = "APIM's built-in all-access subscription is suspended by a PATCH of its state alone (a PUT may not carry its service-wide scope), ADR-053."
  }
  assert {
    condition = alltrue([for name, xml in local.api_policies : (
      strcontains(xml, "<set-header name=\"api-key\" exists-action=\"delete\" />") &&
      strcontains(xml, "<set-query-parameter name=\"api-key\" exists-action=\"delete\" />") &&
      strcontains(xml, "<set-variable name=\"aiplz-subscription\" value=\"@{") &&
      length(regexall("Subscription\\.(Key|PrimaryKey|SecondaryKey)", xml)) == 0 &&
      strcontains(module.shared_fragment["aiplz-errors"].xml, "SubscriptionKeyNotFound") && strcontains(module.shared_fragment["aiplz-errors"].xml, "SubscriptionKeyInvalid")
    )])
    error_message = "Both API policies record the key's subscription (never the key), remove the key before the backend, and aiplz-errors names APIM's key refusals."
  }
}

run "the_all_access_subscription_may_be_left_alone" {
  command = plan

  variables {
    all_access_subscription_id = null
  }

  assert {
    condition     = length(azapi_resource_action.all_access_subscription) == 0 && output.gateway_access.all_access_subscription == null
    error_message = "all_access_subscription_id = null leaves APIM's built-in subscription alone."
  }
}

run "private_only_gateway_has_one_api" {
  command = plan

  variables {
    foundry_agents_enabled = false
  }

  assert {
    condition     = jsonencode(keys(local.apis)) == jsonencode(["azure-openai"]) && length(module.api) == 1 && output.foundry_api_id == null && output.foundry_api_policy_xml == null && output.foundry_connection_target == null && toset(keys(azurerm_api_management_product_api.gateway_access)) == toset(["staff-assistant", "ward-rota"])
    error_message = "Without the Foundry entrance the gateway has the private API only."
  }
  assert {
    condition     = output.api_policy_xml == file("${path.module}/tests/fixtures/api-policy-two-apps.xml")
    error_message = "The private API's policy does not depend on the switch."
  }
}

run "rejects_a_foundry_project_without_the_entrance" {
  command = plan

  variables {
    onboarding_dir         = "tests/fixtures/with-foundry/dev"
    foundry_agents_enabled = false
  }

  expect_failures = [terraform_data.onboarding_contract]
}

run "rejects_a_public_source_range" {
  command = plan

  variables {
    private_source_ranges = ["10.60.0.0/20", "20.0.0.0/8"]
  }

  expect_failures = [var.private_source_ranges]
}

run "tool_calls_are_masked_and_restored_and_traced_per_entrance" {
  command = plan

  assert {
    condition = alltrue([
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "var calls = message[\"tool_calls\"] as JArray;"),
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "call.SelectToken(\"function.arguments\")"),
      strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "[\"arguments\"] = arguments"),
      strcontains(module.shared_fragment["aiplz-pii-restore"].xml, "call.SelectToken(\"function.arguments\") as JValue"),
    ])
    error_message = "The PII step masks the string values of tool-call arguments and the restore puts them back (ADR-048, ADR-050)."
  }
  assert {
    condition = alltrue([
      for f in ["aiplz-pii-anonymize", "aiplz-pii-restore"] :
      strcontains(module.shared_fragment[f].xml, "<metadata name=\"entrance\" value=\"@(context.Variables.GetValueOrDefault<string>(\"aiplz-entrance\", \"private\"))\" />")
    ])
    error_message = "Both content traces record the entrance."
  }
}

# ------------------------------------------------------------------ the usage pipeline (aiplz-platform ADR-051)

run "usage_pipeline_off_sends_no_events" {
  command = plan

  assert {
    condition     = !contains(output.shared_fragments, "aiplz-usage-event") && !strcontains(output.api_policy_xml, "aiplz-usage") && !strcontains(module.shared_fragment["aiplz-pii-anonymize"].xml, "log-to-eventhub")
    error_message = "Off (the lab's default): no usage fragment, and the policies are the golden files above."
  }
}

run "usage_pipeline_on_sends_one_event_per_request" {
  command = plan

  variables {
    usage_pipeline_enabled = true
  }

  assert {
    condition     = contains(output.shared_fragments, "aiplz-usage-event") && module.shared_fragment["aiplz-usage-event"].xml == file("${path.module}/tests/fixtures/aiplz-usage-event.xml")
    error_message = "The usage event fragment changed (tests/fixtures/aiplz-usage-event.xml, ADR-051)."
  }
  assert {
    condition     = output.api_policy_xml == file("${path.module}/tests/fixtures/api-policy-usage.xml") && output.foundry_api_policy_xml == file("${path.module}/tests/fixtures/api-policy-foundry-usage.xml")
    error_message = "Both entrances' policies with the usage event changed (tests/fixtures/api-policy-usage.xml, api-policy-foundry-usage.xml)."
  }
  assert {
    condition     = module.shared_fragment["aiplz-pii-anonymize"].xml == file("${path.module}/tests/fixtures/aiplz-pii-anonymize-usage.xml")
    error_message = "The PII step with its refusals' usage events changed (tests/fixtures/aiplz-pii-anonymize-usage.xml)."
  }
  assert {
    condition = can(regex(join(".*", ["(?s)",
      "<outbound>", "<base />", "aiplz-backend-end", "fragment-id=\"aiplz-pii-restore\"", "fragment-id=\"aiplz-strip-headers\"", "fragment-id=\"aiplz-usage-event\"", "</outbound>",
      "<on-error>", "<base />", "fragment-id=\"aiplz-errors\"", "fragment-id=\"aiplz-strip-headers\"", "fragment-id=\"aiplz-usage-event\"", "</on-error>",
    ]), output.api_policy_xml))
    error_message = "The event is the last step of outbound and on-error: it sees the final status, the uniform error code and the restored answer's usage block."
  }
  assert {
    # One event before every refusal the gateway answers itself after the token: the API policy's caller_not_onboarded
    # and the PII step's four (the app fragment's model_not_allowed is tested in modules/app-onboarding).
    condition = (
      length(regexall("aiplz-usage-refusal\" value=\"caller_not_onboarded\"", output.api_policy_xml)) == 1 &&
      length(regexall("aiplz-usage-refusal\" value=\"(streaming_not_supported|pii_check_too_large|pii_check_unavailable|pii_blocked)\"", module.shared_fragment["aiplz-pii-anonymize"].xml)) == 4 &&
      length(regexall("<log-to-eventhub logger-id=\"usage-eventhub-logger\">", module.shared_fragment["aiplz-pii-anonymize"].xml)) == 4 &&
      !strcontains(output.api_policy_xml, "value=\"private_access_only\"")
    )
    error_message = "Every refusal after the token leaves its event; private_access_only (no token yet) leaves none."
  }
}

# The rule of the ledger: an event carries counts and metadata, never message text or a personal data value.
run "usage_event_never_carries_message_fields" {
  command = plan

  variables {
    usage_pipeline_enabled = true
  }

  assert {
    condition = jsonencode(sort(distinct(regexall("new JProperty\\(\"([A-Za-z]+)\"", local.usage_event)[*][0]))) == jsonencode(sort([
      "id", "timestamp", "operationId", "env", "entrance", "app", "callerKind", "dataClassification", "apimSubscriptionId", "apimProduct", "operation", "deploymentName",
      "model", "statusCode", "outcome", "errorCode", "promptTokens", "responseTokens", "totalTokens", "tokensSource", "stream",
      "durationMs", "backendLatencyMs", "piiEntityCount", "piiEntities", "piiMode", "piiDetector", "schemaVersion",
    ]))
    error_message = "The event has exactly the fields of aiplz-platform functions/usage-ledger/usage_schema.json."
  }
  assert {
    condition = alltrue([for forbidden in [
      "Request.Body", "\"messages\"", "\"choices\"", "\"content\"", "\"input\"", "\"data\"", "tool_calls",
      "pii-mapping", "pii-masked-body", "pii-log-prompt", "pii-log-completion", "pii-segments", "pii-documents", "pii-entities\"",
      "caller-oid\", \"", "IpAddress", "Subscription.Key", "PrimaryKey", "SecondaryKey", "api-key",
    ] : !strcontains(local.usage_event, forbidden)])
    error_message = "The event never reads the request body, the answer's choices or data, the PII step's values (mapping, masked text, segments, entities), the caller's address or object ID, or the gateway key."
  }
  assert {
    condition     = length(regexall("context\\.Response\\.Body\\.As<JObject>\\(preserveContent: true\\)", local.usage_event)) == 1 && strcontains(local.usage_event, "body[\"usage\"]") && strcontains(local.usage_event, "body[\"model\"]")
    error_message = "Of the answer, only its usage block and model name are read, and the body is preserved for the caller."
  }
}

run "usage_pipeline_needs_the_platforms_logger" {
  command = plan

  variables {
    usage_pipeline_enabled = true
  }

  providers = {
    azurerm = azurerm
    azapi   = azapi.without_usage_logger
  }

  expect_failures = [check.usage_logger_exists]
}
