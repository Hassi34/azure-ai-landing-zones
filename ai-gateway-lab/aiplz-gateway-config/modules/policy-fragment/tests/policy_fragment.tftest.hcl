# Unit tests (mocked provider, plan only): terraform init -backend=false && terraform test

mock_provider "azapi" {
  override_during = plan
}

variables {
  api_management_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-gw-dev-eus2/providers/Microsoft.ApiManagement/service/apim-aiplz-dev-eus2-abcde"
  name              = "aiplz-token-metrics"
  description       = "Token metrics per app, model and env (aiplz-gateway-config/stacks/apis)."
  xml               = "<fragment>\n    <set-variable name=\"x\" value=\"1\" />\n</fragment>\n"
}

run "raw_xml_with_hash_triggered_update" {
  command = plan

  assert {
    condition     = azapi_resource.this.type == "Microsoft.ApiManagement/service/policyFragments@2024-05-01" && azapi_resource.this.name == "aiplz-token-metrics"
    error_message = "The fragment is a policyFragments resource named after its fragment ID."
  }
  assert {
    condition     = azapi_resource.this.body.properties.format == "rawxml" && azapi_resource.this.body.properties.value == var.xml
    error_message = "The XML is sent as rawxml, unchanged."
  }
  assert {
    condition     = azapi_resource_action.update.method == "PUT" && azapi_resource_action.update.body.properties.value == var.xml
    error_message = "Content changes go out as an idempotent PUT of the same body."
  }
  assert {
    condition     = terraform_data.content_hash.input == sha256(jsonencode([var.xml, var.description]))
    error_message = "The update is triggered by the hash of the XML and description."
  }
}

run "rejects_xml_without_a_fragment_root" {
  command = plan

  variables {
    xml = "<policies><inbound /></policies>"
  }

  expect_failures = [var.xml]
}

run "rejects_invalid_fragment_id" {
  command = plan

  variables {
    name = "app_staff assistant"
  }

  expect_failures = [var.name]
}
