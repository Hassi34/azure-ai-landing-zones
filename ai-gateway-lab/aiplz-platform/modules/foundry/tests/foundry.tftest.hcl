# modules/foundry: keyless private account, deployments, private endpoint with three zones.
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan
}

mock_provider "azapi" {
  override_during = plan
}

variables {
  name                = "aif-aiplz-dev-eus2-abc12"
  resource_group_name = "rg-aiplz-ai-dev-eus2"
  location            = "eastus2"
  deployments = {
    "gpt-5-mini"             = { model_name = "gpt-5-mini", model_version = "2025-08-07", sku_name = "GlobalStandard", capacity = 100 }
    "text-embedding-3-small" = { model_name = "text-embedding-3-small", model_version = "1", sku_name = "DataZoneStandard", capacity = 100 }
  }
  private_endpoint = {
    name      = "pe-aif-aiplz-dev"
    subnet_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-pe"
    private_dns_zone_ids = [
      "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.cognitiveservices.azure.com",
      "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.openai.azure.com",
      "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.services.ai.azure.com",
    ]
    application_security_group_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/applicationSecurityGroups/asg-aiplz-aif-pe-dev-eus2"
  }
  log_analytics_workspace_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.OperationalInsights/workspaces/log-aiplz-dev-eus2"
}

run "account_is_keyless_and_private" {
  command = plan

  assert {
    condition = (
      azurerm_cognitive_account.this.kind == "AIServices" &&
      azurerm_cognitive_account.this.custom_subdomain_name == var.name &&
      azurerm_cognitive_account.this.local_auth_enabled == false &&
      azurerm_cognitive_account.this.public_network_access_enabled == false &&
      one(azurerm_cognitive_account.this.network_acls).default_action == "Deny"
    )
    error_message = "AIServices, custom subdomain = name, no keys, no public access, ACL deny (ADR-036 policies would deny anything else)."
  }
}

run "deployments_follow_the_design" {
  command = plan

  assert {
    condition = (
      azurerm_cognitive_deployment.this["gpt-5-mini"].sku[0].name == "GlobalStandard" &&
      azurerm_cognitive_deployment.this["gpt-5-mini"].model[0].version == "2025-08-07" &&
      azurerm_cognitive_deployment.this["text-embedding-3-small"].sku[0].name == "DataZoneStandard" &&
      azurerm_cognitive_deployment.this["text-embedding-3-small"].sku[0].capacity == 100 &&
      alltrue([for d in azurerm_cognitive_deployment.this : d.rai_policy_name == "Microsoft.DefaultV2" && d.model[0].format == "OpenAI"])
    )
    error_message = "gpt-5-mini GlobalStandard + text-embedding-3-small DataZoneStandard, default content filter (ADR-009)."
  }
}

run "private_endpoint_binds_three_zones" {
  command = plan

  assert {
    condition = (
      azurerm_private_endpoint.account.private_service_connection[0].subresource_names == tolist(["account"]) &&
      length(azurerm_private_endpoint.account.private_dns_zone_group[0].private_dns_zone_ids) == 3 &&
      azurerm_private_endpoint_application_security_group_association.account.application_security_group_id == var.private_endpoint.application_security_group_id
    )
    error_message = "One private endpoint (subresource account), three zones in one group, joined to the Foundry ASG."
  }

  assert {
    condition     = azurerm_monitor_diagnostic_setting.account.log_analytics_workspace_id == var.log_analytics_workspace_id && length(azurerm_monitor_diagnostic_setting.account.enabled_metric) == 1
    error_message = "Diagnostics go to the platform workspace."
  }
}

run "a_leftover_diagnostic_setting_is_deleted_first" {
  command = plan

  override_resource {
    target          = azurerm_cognitive_account.this
    override_during = plan
    values = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2/providers/Microsoft.CognitiveServices/accounts/aif-aiplz-dev-eus2-abc12"
    }
  }

  assert {
    condition = (
      azapi_resource_action.clear_leftover_diagnostic_setting.method == "DELETE" &&
      azapi_resource_action.clear_leftover_diagnostic_setting.resource_id == "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2/providers/Microsoft.CognitiveServices/accounts/aif-aiplz-dev-eus2-abc12/providers/Microsoft.Insights/diagnosticSettings/diag-aif-aiplz-dev-eus2-abc12" &&
      azurerm_monitor_diagnostic_setting.account.name == "diag-aif-aiplz-dev-eus2-abc12"
    )
    error_message = "A setting left over from an account deleted outside Terraform is deleted first, and only the one with our name."
  }
}

run "missing_dns_zone_is_rejected" {
  command = plan

  variables {
    private_endpoint = {
      name                          = "pe-aif-aiplz-dev"
      subnet_id                     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg/providers/Microsoft.Network/virtualNetworks/v/subnets/snet-pe"
      private_dns_zone_ids          = ["/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg/providers/Microsoft.Network/privateDnsZones/privatelink.openai.azure.com"]
      application_security_group_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg/providers/Microsoft.Network/applicationSecurityGroups/asg"
    }
  }

  expect_failures = [var.private_endpoint]
}

run "provisioned_sku_is_rejected" {
  command = plan

  variables {
    deployments = {
      "gpt-5-mini" = { model_name = "gpt-5-mini", model_version = "2025-08-07", sku_name = "ProvisionedManaged", capacity = 15 }
    }
  }

  expect_failures = [var.deployments]
}
