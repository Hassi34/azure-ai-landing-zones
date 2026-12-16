# Unit tests (mocked providers, plan only): terraform init -backend=false && terraform test
# Golden files: tests/fixtures/*.xml hold the exact fragment XML. A failure means the generated policy changed:
# review the diff, and update the golden file only if the change is intended (ADR-041).

mock_provider "azurerm" {
  override_during = plan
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
  target          = azapi_resource_action.regenerate_key
  override_during = apply
}

variables {
  environment = "dev"
  app = {
    name        = "staff-assistant"
    owner_group = "grp-agent-sta-devs"
    callers = [
      { name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" },
    ]
    models            = ["gpt-5-mini", "text-embedding-3-small"]
    tokens_per_minute = 5000
    tokens_per_month  = 500000
    prompt_shields    = true
    data_protection   = { data_classification = "confidential" }
  }
  api_management_id      = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-gw-dev-eus2/providers/Microsoft.ApiManagement/service/apim-aiplz-dev-eus2-abcde"
  fragment_template_path = "../../policies/app-fragment.xml.tftpl"
  gateway_access = {
    product_prefix          = "aiplz-"
    subscription_prefix     = "aiplz-"
    gateway_key_name_prefix = "aiplz-gateway-key-"
    key_header              = "api-key"
  }
  key_vault_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.KeyVault/vaults/kvagentstadevabcde"
}

run "one_app_golden_fragment" {
  command = plan

  assert {
    condition     = output.fragment_xml == file("${path.module}/tests/fixtures/app-staff-assistant.xml")
    error_message = "The app fragment changed (tests/fixtures/app-staff-assistant.xml)."
  }
  assert {
    condition     = module.fragment.name == "app-staff-assistant"
    error_message = "The fragment ID is app-<app>, the name the caller registry includes."
  }
  assert {
    condition = alltrue([
      strcontains(output.fragment_xml, "<set-variable name=\"data-classification\" value=\"confidential\" />"),
      strcontains(output.fragment_xml, "<set-variable name=\"pii-mode\" value=\"anonymize\" />"),
      strcontains(output.fragment_xml, "<set-variable name=\"pii-extra-categories\" value=\"@(\"\")\" />"),
      strcontains(output.fragment_xml, "<set-variable name=\"log-content\" value=\"@(true)\" />"),
    ])
    error_message = "confidential data with only its classification gets the defaults: anonymize, no extra categories, masked content logged (ADR-048)."
  }
  assert {
    condition     = output.data_protection.data_classification == "confidential" && output.data_protection.pii_mode == "anonymize" && length(output.data_protection.extra_categories) == 0 && output.data_protection.log_content
    error_message = "The data_protection output is what the fragment sets."
  }
}

run "data_protection_settings_golden_fragment" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini", "text-embedding-3-small"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential", pii_mode = "detect", extra_categories = ["Age", "Date"], log_content = false }
    }
  }

  assert {
    condition     = output.fragment_xml == file("${path.module}/tests/fixtures/app-staff-assistant-detect.xml")
    error_message = "The app fragment changed (tests/fixtures/app-staff-assistant-detect.xml)."
  }
}

run "partial_data_protection_keeps_the_other_defaults" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential", pii_mode = "block", extra_categories = null, log_content = null }
    }
  }

  assert {
    condition = alltrue([
      strcontains(output.fragment_xml, "<set-variable name=\"pii-mode\" value=\"block\" />"),
      strcontains(output.fragment_xml, "<set-variable name=\"pii-extra-categories\" value=\"@(\"\")\" />"),
      strcontains(output.fragment_xml, "<set-variable name=\"log-content\" value=\"@(true)\" />"),
    ])
    error_message = "A null data_protection attribute (a key left out of the onboarding file) takes its default."
  }
}

run "two_callers_and_content_safety_off_golden_fragment" {
  command = plan

  variables {
    app = {
      name        = "ward-rota"
      owner_group = "grp-agent-wro-devs"
      callers = [
        { name = "id-agent-wro-dev-eus2", object_id = "22222222-2222-4222-8222-222222222222" },
        { name = "id-agent-wro-batch-dev-eus2", object_id = "33333333-3333-4333-8333-333333333333" },
      ]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 2000
      tokens_per_month  = 100000
      prompt_shields    = false
      data_protection   = { data_classification = "general", pii_mode = "anonymize" }
    }
  }

  assert {
    condition     = output.fragment_xml == file("${path.module}/tests/fixtures/app-ward-rota-content-safety-off.xml")
    error_message = "The app fragment changed (tests/fixtures/app-ward-rota-content-safety-off.xml)."
  }
}

# The landing zone's network is attached by its own file and state (modules/landing-zone-attachment, ADR-052): an agent
# gets its fragment only, so two agents in one landing zone never create a second peering.
run "an_agent_gets_its_fragment_only" {
  command = plan

  assert {
    condition     = output.names == { fragment = "app-staff-assistant", product = "aiplz-staff-assistant", subscription = "aiplz-staff-assistant", key_secret = "aiplz-gateway-key-staff-assistant" }
    error_message = "The module names the fragment and the gateway access (ADR-053), never a peering or a DNS link (ADR-052)."
  }
  assert {
    condition = (
      output.entrance == "private" &&
      strcontains(output.fragment_xml, "<set-variable name=\"caller-kind\" value=\"app\" />") &&
      strcontains(output.fragment_xml, "context.Variables.GetValueOrDefault<string>(\"aiplz-entrance\", \"\") == \"private\" && (oid == ")
    )
    error_message = "An app (the default kind) is admitted on the private entrance only (ADR-050)."
  }
}

run "rejects_client_id_style_uppercase_object_id" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-11111111111A" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential" }
    }
  }

  expect_failures = [var.app]
}

run "rejects_monthly_quota_below_the_minute_limit" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 4000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential" }
    }
  }

  expect_failures = [var.app]
}

run "rejects_an_unknown_pii_mode" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential", pii_mode = "mask" }
    }
  }

  expect_failures = [var.app]
}

run "rejects_an_extra_category_other_than_age_and_date" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential", extra_categories = ["Age", "Person"] }
    }
  }

  expect_failures = [var.app]
}

run "rejects_an_extra_category_twice" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential", extra_categories = ["Date", "Date"] }
    }
  }

  expect_failures = [var.app]
}

# ---------------------------------------------------------------------------------------------- data classification
# The classification decides the PII mode (ADR-048): its default, the other modes it allows, and detect in dev only
# (in prod for highly_confidential only). Every allowed and refused pair below.

run "public_data_defaults_to_block" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "public" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "block" && strcontains(output.fragment_xml, "<set-variable name=\"data-classification\" value=\"public\" />") && strcontains(output.fragment_xml, "<set-variable name=\"pii-mode\" value=\"block\" />")
    error_message = "public data without a pii_mode gets block."
  }
}

run "general_data_defaults_to_block" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "general" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "block" && strcontains(output.fragment_xml, "<set-variable name=\"data-classification\" value=\"general\" />") && strcontains(output.fragment_xml, "<set-variable name=\"pii-mode\" value=\"block\" />")
    error_message = "general data without a pii_mode gets block."
  }
}

run "highly_confidential_data_defaults_to_off" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "highly_confidential" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "off" && strcontains(output.fragment_xml, "<set-variable name=\"data-classification\" value=\"highly_confidential\" />") && strcontains(output.fragment_xml, "<set-variable name=\"pii-mode\" value=\"off\" />")
    error_message = "highly_confidential data without a pii_mode gets off."
  }
}

run "allows_anonymize_for_public_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "public", pii_mode = "anonymize" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "anonymize"
    error_message = "public data may choose anonymize in dev."
  }
}

run "allows_anonymize_for_general_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "general", pii_mode = "anonymize" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "anonymize"
    error_message = "general data may choose anonymize in dev."
  }
}

run "allows_block_for_confidential_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential", pii_mode = "block" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "block"
    error_message = "confidential data may choose block in dev."
  }
}

run "allows_anonymize_for_highly_confidential_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "highly_confidential", pii_mode = "anonymize" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "anonymize"
    error_message = "highly_confidential data may choose anonymize in dev."
  }
}

run "allows_block_for_highly_confidential_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "highly_confidential", pii_mode = "block" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "block"
    error_message = "highly_confidential data may choose block in dev."
  }
}

run "allows_detect_for_public_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "public", pii_mode = "detect" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "detect"
    error_message = "public data may choose detect in dev."
  }
}

run "allows_detect_for_general_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "general", pii_mode = "detect" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "detect"
    error_message = "general data may choose detect in dev."
  }
}

run "allows_detect_for_confidential_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential", pii_mode = "detect" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "detect"
    error_message = "confidential data may choose detect in dev."
  }
}

run "allows_detect_for_highly_confidential_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "highly_confidential", pii_mode = "detect" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "detect"
    error_message = "highly_confidential data may choose detect in dev."
  }
}

run "allows_detect_for_highly_confidential_data_in_prod" {
  command = plan

  variables {
    environment = "prod"
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "highly_confidential", pii_mode = "detect" }
    }
  }

  assert {
    condition     = output.data_protection.pii_mode == "detect"
    error_message = "highly_confidential data may choose detect in prod."
  }
}

run "rejects_off_for_public_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "public", pii_mode = "off" }
    }
  }

  expect_failures = [var.app]
}

run "rejects_off_for_general_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "general", pii_mode = "off" }
    }
  }

  expect_failures = [var.app]
}

run "rejects_off_for_confidential_data_in_dev" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential", pii_mode = "off" }
    }
  }

  expect_failures = [var.app]
}

run "rejects_detect_for_public_data_in_prod" {
  command = plan

  variables {
    environment = "prod"
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "public", pii_mode = "detect" }
    }
  }

  expect_failures = [var.app]
}

run "rejects_detect_for_general_data_in_prod" {
  command = plan

  variables {
    environment = "prod"
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "general", pii_mode = "detect" }
    }
  }

  expect_failures = [var.app]
}

run "rejects_detect_for_confidential_data_in_prod" {
  command = plan

  variables {
    environment = "prod"
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential", pii_mode = "detect" }
    }
  }

  expect_failures = [var.app]
}

run "rejects_an_unknown_classification" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "secret" }
    }
  }

  expect_failures = [var.app]
}

# ---------------------------------------------------------------------------------------------- detector
# language (Azure AI Language) by default; deid (Health Data Services de-identification) on request (ADR-048).

run "deid_detector_reaches_the_fragment" {
  command = plan

  variables {
    app = {
      name              = "clinic-notes"
      owner_group       = "grp-agent-cln-devs"
      callers           = [{ name = "id-agent-cln-dev-eus2", object_id = "44444444-4444-4444-8444-444444444444" }]
      models            = ["text-embedding-3-small"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "highly_confidential", pii_mode = "anonymize", detector = "deid", extra_categories = ["Hospital", "Date"] }
    }
  }

  assert {
    condition = alltrue([
      strcontains(output.fragment_xml, "<set-variable name=\"pii-detector\" value=\"deid\" />"),
      strcontains(output.fragment_xml, "<set-variable name=\"pii-extra-categories\" value=\"@(\"Hospital,Date\")\" />"),
      output.data_protection.detector == "deid",
    ])
    error_message = "detector deid and its opt-in categories reach the app's fragment."
  }
}

run "language_is_the_default_detector" {
  command = plan

  assert {
    condition     = output.data_protection.detector == "language" && strcontains(output.fragment_xml, "<set-variable name=\"pii-detector\" value=\"language\" />")
    error_message = "Without a detector the app uses Azure AI Language."
  }
}

run "rejects_an_unknown_detector" {
  command = plan

  variables {
    app = {
      name              = "clinic-notes"
      owner_group       = "grp-agent-cln-devs"
      callers           = [{ name = "id-agent-cln-dev-eus2", object_id = "44444444-4444-4444-8444-444444444444" }]
      models            = ["text-embedding-3-small"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential", detector = "presidio" }
    }
  }

  expect_failures = [var.app]
}

run "rejects_deid_categories_with_the_language_detector" {
  command = plan

  variables {
    app = {
      name              = "clinic-notes"
      owner_group       = "grp-agent-cln-devs"
      callers           = [{ name = "id-agent-cln-dev-eus2", object_id = "44444444-4444-4444-8444-444444444444" }]
      models            = ["text-embedding-3-small"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential", extra_categories = ["Hospital"] }
    }
  }

  expect_failures = [var.app]
}

# ---------------------------------------------------------------------------------------------- kind (ADR-050)
# A Foundry project's prompt agents call the public Foundry entrance from Microsoft's managed agent inference plane:
# the fragment matches on that entrance only.

run "foundry_project_golden_fragment" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant-foundry"
      kind              = "foundry-project"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "proj-agent-sta-fdry-dev", object_id = "55555555-5555-4555-8555-555555555555" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential" }
    }
    key_vault_id = null
    foundry_connection = {
      project_id            = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.CognitiveServices/accounts/aif-agent-sta-dev-eus2-abcde/projects/proj-agent-sta-fdry-dev"
      name                  = "aiplz-gateway"
      target                = "https://apim-aiplz-dev-eus2-abcde.azure-api.net/foundry/openai"
      audience              = "api://app-aigw-dev"
      inference_api_version = "2024-10-21"
    }
  }

  assert {
    condition     = output.fragment_xml == file("${path.module}/tests/fixtures/app-staff-assistant-foundry.xml")
    error_message = "The Foundry project's fragment changed (tests/fixtures/app-staff-assistant-foundry.xml)."
  }
  assert {
    condition = (
      output.entrance == "foundry" &&
      strcontains(output.fragment_xml, "<set-variable name=\"caller-kind\" value=\"foundry-project\" />") &&
      strcontains(output.fragment_xml, "context.Variables.GetValueOrDefault<string>(\"aiplz-entrance\", \"\") == \"foundry\" && (oid == \"55555555-5555-4555-8555-555555555555\")") &&
      strcontains(output.fragment_xml, "<set-variable name=\"pii-mode\" value=\"anonymize\" />")
    )
    error_message = "A foundry-project is admitted on the Foundry entrance only, with the same data protection as any app."
  }
}

run "rejects_an_unknown_kind" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      kind              = "hosted-agent"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential" }
    }
  }

  expect_failures = [var.app]
}

# The usage pipeline (aiplz-platform ADR-051): the model refusal leaves its usage event first, inline (a fragment cannot
# include a fragment), and the token limit keeps a streamed answer's count for that answer's event.
run "usage_event_before_the_model_refusal" {
  command = plan

  variables {
    usage_event_xml = file("tests/fixtures/usage-event.xml")
  }

  assert {
    condition     = output.fragment_xml == file("${path.module}/tests/fixtures/app-staff-assistant-usage.xml")
    error_message = "The app fragment with the usage event changed (tests/fixtures/app-staff-assistant-usage.xml)."
  }
  assert {
    condition = can(regex(join(".*", ["(?s)",
      "aiplz-usage-refusal\" value=\"model_not_allowed\"", "<log-to-eventhub logger-id=\"usage-eventhub-logger\">", "<return-response>",
      "tokens-consumed-variable-name=\"aiplz-tokens-consumed\"",
    ]), output.fragment_xml))
    error_message = "The event comes before the refusal's return-response; the token limit records aiplz-tokens-consumed."
  }
}

run "no_usage_event_without_the_pipeline" {
  command = plan

  assert {
    condition     = !strcontains(output.fragment_xml, "log-to-eventhub") && !strcontains(output.fragment_xml, "aiplz-tokens-consumed")
    error_message = "Off (the lab's default): the fragment is the golden file app-staff-assistant.xml."
  }
}

run "usage_event_must_be_the_rendered_snippet" {
  command = plan

  variables {
    usage_event_xml = "<trace source=\"x\">@(context.Request.Body.As<string>())</trace>"
  }

  expect_failures = [var.usage_event_xml]
}

# ADR-053: the agent's gateway key. A product and subscription of its own; the key never enters state.
run "container_agent_key_goes_to_its_key_vault" {
  command = plan

  assert {
    condition = (
      azurerm_api_management_product.this.product_id == "aiplz-staff-assistant" &&
      azurerm_api_management_product.this.api_management_name == "apim-aiplz-dev-eus2-abcde" &&
      azurerm_api_management_product.this.resource_group_name == "rg-aiplz-gw-dev-eus2" &&
      azurerm_api_management_product.this.subscription_required && !azurerm_api_management_product.this.approval_required && azurerm_api_management_product.this.published
    )
    error_message = "The agent's product requires a subscription, needs no approval and is published (ADR-053)."
  }
  assert {
    condition = (
      azapi_resource.subscription.name == "aiplz-staff-assistant" &&
      azapi_resource.subscription.body.properties.scope == "${var.api_management_id}/products/aiplz-staff-assistant" &&
      azapi_resource.subscription.body.properties.state == "active" &&
      azapi_resource.subscription.body.properties.allowTracing == false &&
      length(azapi_resource.subscription.response_export_values) == 0
    )
    error_message = "The subscription is the product's, active, without tracing, and exports nothing (a GET returns no keys)."
  }
  assert {
    condition = (
      azapi_resource_action.regenerate_key.action == "regeneratePrimaryKey" &&
      time_rotating.key.rotation_days == 60 &&
      terraform_data.key_roll.input.key_generation == 1
    )
    error_message = "APIM regenerates the primary key every 60 days or when key_generation rises."
  }
  assert {
    condition = (
      length(azapi_resource_action.key_secret) == 1 &&
      azapi_resource_action.key_secret[0].method == "PUT" &&
      azapi_resource_action.key_secret[0].type == "Microsoft.KeyVault/vaults/secrets@2023-07-01" &&
      azapi_resource_action.key_secret[0].resource_id == "${var.key_vault_id}/secrets/aiplz-gateway-key-staff-assistant" &&
      !can(azapi_resource_action.key_secret[0].body.properties.value) &&
      azapi_resource_action.key_secret[0].body.properties.attributes.enabled &&
      length(azapi_resource_action.key_secret[0].response_export_values) == 0 &&
      length(azapi_resource.foundry_connection) == 0
    )
    error_message = "A container agent's key is written to aiplz-gateway-key-<app> in its landing zone's Key Vault through the management plane, never in the body (state), and no Foundry connection is made."
  }
  assert {
    condition = (
      toset(keys(azurerm_role_assignment.key_reader)) == toset(["11111111-1111-4111-8111-111111111111"]) &&
      azurerm_role_assignment.key_reader["11111111-1111-4111-8111-111111111111"].scope == "${var.key_vault_id}/secrets/aiplz-gateway-key-staff-assistant" &&
      azurerm_role_assignment.key_reader["11111111-1111-4111-8111-111111111111"].role_definition_name == "Key Vault Secrets User"
    )
    error_message = "Each caller reads its own app's key only: Key Vault Secrets User on that one secret."
  }
  assert {
    condition     = strcontains(output.fragment_xml, "context.Variables.GetValueOrDefault<string>(\"aiplz-subscription\", \"\") != \"aiplz-staff-assistant\"") && strcontains(output.fragment_xml, "\"subscription_mismatch\"")
    error_message = "The fragment refuses a key that is not the app's own subscription (403 subscription_mismatch)."
  }
  assert {
    condition     = strcontains(output.fragment_xml, "subscription_mismatch") && length(split("subscription_mismatch", output.fragment_xml)) - 1 < length(split("model_not_allowed", output.fragment_xml)) + 3 && strcontains(split("model_not_allowed", output.fragment_xml)[0], "subscription_mismatch")
    error_message = "The key's binding is checked before the model allow-list (and so before the token limit)."
  }
}

run "a_new_key_generation_rolls_the_key" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential" }
      key_generation    = 3
    }
  }

  assert {
    condition     = terraform_data.key_roll.input.key_generation == 3 && output.gateway_access.key_generation == 3 && azapi_resource_action.key_secret[0].body.tags["key-generation"] == "3"
    error_message = "key_generation feeds the key roll and the secret's tag."
  }
}

run "foundry_project_key_goes_to_its_connection" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant-foundry"
      kind              = "foundry-project"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "proj-agent-sta-fdry-dev", object_id = "55555555-5555-4555-8555-555555555555" }]
      models            = ["gpt-5-mini", "text-embedding-3-small"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential" }
    }
    key_vault_id = null
    foundry_connection = {
      project_id            = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.CognitiveServices/accounts/aif-agent-sta-dev-eus2-abcde/projects/proj-agent-sta-fdry-dev"
      name                  = "aiplz-gateway"
      target                = "https://apim-aiplz-dev-eus2-abcde.azure-api.net/foundry/openai"
      audience              = "api://app-aigw-dev"
      inference_api_version = "2024-10-21"
    }
  }

  assert {
    condition = (
      length(azapi_resource.foundry_connection) == 1 &&
      azapi_resource.foundry_connection[0].name == "aiplz-gateway" &&
      azapi_resource.foundry_connection[0].parent_id == var.foundry_connection.project_id &&
      azapi_resource.foundry_connection[0].body.properties.authType == "ProjectManagedIdentity" &&
      azapi_resource.foundry_connection[0].body.properties.target == "https://apim-aiplz-dev-eus2-abcde.azure-api.net/foundry/openai" &&
      azapi_resource.foundry_connection[0].body.properties.audience == "api://app-aigw-dev" &&
      !can(azapi_resource.foundry_connection[0].body.properties.metadata.customHeaders) &&
      length(azapi_resource.foundry_connection[0].response_export_values) == 0 &&
      jsondecode(azapi_resource.foundry_connection[0].body.properties.metadata.models)[*].name == ["gpt-5-mini", "text-embedding-3-small"]
    )
    error_message = "A Foundry project's key travels in its gateway connection's custom header, sent write-only (never in the body or state); the connection lists the file's models."
  }
  assert {
    condition     = length(azapi_resource_action.key_secret) == 0 && length(azurerm_role_assignment.key_reader) == 0 && output.gateway_access.key_secret_id == null
    error_message = "A Foundry project has no Key Vault secret and no reader role."
  }
}

run "rejects_a_container_agent_without_a_key_vault" {
  command = plan

  variables {
    key_vault_id = null
  }

  expect_failures = [var.key_vault_id]
}

run "rejects_a_foundry_project_without_its_connection" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant-foundry"
      kind              = "foundry-project"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "proj-agent-sta-fdry-dev", object_id = "55555555-5555-4555-8555-555555555555" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential" }
    }
    key_vault_id = null
  }

  expect_failures = [var.foundry_connection]
}

run "rejects_a_key_generation_that_is_not_a_positive_integer" {
  command = plan

  variables {
    app = {
      name              = "staff-assistant"
      owner_group       = "grp-agent-sta-devs"
      callers           = [{ name = "id-agent-sta-asst-dev-eus2", object_id = "11111111-1111-4111-8111-111111111111" }]
      models            = ["gpt-5-mini"]
      tokens_per_minute = 5000
      tokens_per_month  = 500000
      prompt_shields    = true
      data_protection   = { data_classification = "confidential" }
      key_generation    = 0
    }
  }

  expect_failures = [var.app]
}
