# Plans the stack with the committed values of zava-ai-gateway-config (scripts/ci/check-config.sh):
#   terraform test -filter=tests/examples.tftest.hcl -var-file=<env>/common.tfvars -var-file=<env>/<stack>.tfvars -var=subscription_id=<guid>
# Mocked providers: it checks types and validations, not Azure.

mock_provider "azurerm" {
  override_during = plan

  mock_data "azurerm_api_management" {
    defaults = {
      id                  = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aigw-dev/providers/Microsoft.ApiManagement/service/apim-aigw-dev"
      resource_group_name = "rg-aigw-dev"
      gateway_url         = "https://apim-aigw-dev.azure-api.net"
    }
  }
  mock_data "azurerm_user_assigned_identity" {
    defaults = {
      client_id = "00000000-0000-0000-0000-0000000000c1"
    }
  }
  mock_data "azurerm_cognitive_account" {
    defaults = {
      id       = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aigw-dev/providers/Microsoft.CognitiveServices/accounts/aif"
      location = "eastus2"
      endpoint = "https://aif.cognitiveservices.azure.com/"
    }
  }
}
mock_provider "azapi" {
  override_during = plan

  mock_data "azapi_resource" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aigw-dev/providers/Microsoft.ApiCenter/services/apic-aigw-dev"
    }
  }
}

# Two platform accounts (+ one unrelated account) and their deployments, for each
# environment name the examples use (the prefix is aif-<workload>-<environment>-).
override_data {
  target = data.azapi_resource_list.foundry_accounts[0]
  values = {
    output = {
      accounts = [
        { name = "aif-aigw-dev-eus2-78b2", location = "eastus2", endpoint = "https://a" },
        { name = "aif-aigw-prod-eus2-9ac5", location = "eastus2", endpoint = "https://b" },
        { name = "other-account", location = "westeurope", endpoint = "https://c" },
      ]
    }
  }
}
override_data {
  target = data.azapi_resource_list.deployments
  values = {
    output = {
      deployments = [
        { name = "gpt-5-nano", sku = "DataZoneStandard", capacity = 50, format = "OpenAI", version = "2025-08-07" },
        { name = "text-embedding-3-small", sku = "DataZoneStandard", capacity = 100, format = "OpenAI", version = "1" },
      ]
    }
  }
}
override_data {
  target = data.azapi_resource_list.fragments
  values = {
    output = { names = ["security-handler", "raise-alert-events", "set-response-headers", "strip-backend-headers", "ai-foundry-compatibility", "semantic-cache-lookup", "semantic-cache-store", "usage-event", "llm-safety-settings", "pii-anonymization", "pii-deanonymization", "pii-audit", "content-safety"] }
  }
}

run "example" {
  command = plan
}
