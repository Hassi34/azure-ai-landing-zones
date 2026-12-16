# AI gateway platform stack (prod): APIM, Foundry + models, Key Vault, usage pipeline, API Center, AI trace
# workspace. Cost profile: zava-ai-platform/gateway/README.md#cost.

# APIM StandardV2: outbound VNet integration + inbound private endpoint, public access off; needs the
# resource-scoped Deny-Apim-Sku-Vnet exemption from the platform layer (ai-platform ADR-0004). A new
# StandardV2 is created public and closed on the next apply. Expensive (~$700/month): the lab runs prod
# only on demand (lab on/off pipeline, platform ADR-0059).
apim = {
  sku                   = "StandardV2"
  capacity              = 1
  vnet_mode             = "integration"
  private_endpoint      = true
  public_network_access = false
  publisher_name        = "Zava AI Platform"
  publisher_email       = "ai-platform-ops@contoso.com" # role mailbox for APIM notifications
}

features = {
  api_center     = true  # MCP / A2A catalogue (ai-platform ADR-0014)
  semantic_cache = false # no Azure Managed Redis (ai-platform ADR-0013)
}

# API Center Free. East US: API Center isn't offered in East US 2; it holds catalogue metadata only.
api_center = {
  sku      = "Free"
  location = "eastus"
}

# One Foundry account in East US 2 (ai-platform ADR-0008) with Azure OpenAI models only (ADR-0006),
# Data Zone Standard US (ADR-0007). gpt-5-nano is the cheapest current chat model; text-embedding-3-small
# serves AI Search vectorisation through the gateway (ADR-0029). Capacity = thousands of tokens per
# minute of quota, not cost (pay per token). ai-platform ADR-0104.
foundry = {
  enabled = true
  instances = [{
    location                  = "eastus2"
    network_injection_enabled = false # the gateway runs no agents
  }]
  models = [
    { name = "gpt-5-nano", version = "2025-08-07", sku = "DataZoneStandard", capacity = 100 },
    { name = "text-embedding-3-small", version = "1", sku = "DataZoneStandard", capacity = 100 },
  ]
  external_access           = false
  network_injection_enabled = false
}

key_vault = {
  public_network_access_enabled = false
  network_acl_default_action    = "Deny"
}

# Usage pipeline: Event Hub -> Logic App Standard (Workflow Standard WS1, private endpoint, public access
# off) -> Cosmos DB serverless (ai-platform ADR-0005). The storage account needs the time-boxed
# Deny-Storage-Shared-Key exemption from the platform layer (platform ADR-0075).
usage_pipeline = {
  eventhub = { capacity = 1, public_network_access = "Disabled" }
  cosmos   = { public_network_access = "Disabled" }
  logic_app = {
    hosting               = "workflow_standard"
    sku                   = "WS1"
    worker_count          = 1
    private_endpoint      = true
    public_network_access = false
    code_deploy           = true # zip deploy from the Managed DevOps Pool through the hub
  }
}

# The workspace created here is the environment's AI trace workspace (log-aigw-trace-<env>-eus2-001,
# 30 days, ai-platform ADR-0010, ADR-0027). APIM sends only its LLM log there; GatewayLogs and the other
# services' resource logs reach the central workspace by Azure Policy (ai-platform ADR-0102).
monitoring = {
  retention_in_days            = 30
  apim_log_categories          = ["GatewayLlmLogs"]
  policy_managed_diagnostics   = ["cosmosdb", "eventhub", "foundry", "logic_app"]
  app_insights_entra_ingestion = true
  public_ingestion_enabled     = true # AMPLS ingestion Open first (platform ADR-0071)
  public_query_enabled         = true
  # Join the hub AMPLS in sub-platform (platform ADR-0120); vending grants the apply identity the AMPLS
  # scoped-resource role (platform ADR-0123).
  existing_private_link_scope_id = "/subscriptions/22222222-2222-4222-8222-222222222222/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Insights/privateLinkScopes/ampls-hub-eus2-001"
}

# Caller bodies hold PHI: never logged; backend (anonymised) bodies up to 8 KB to App Insights.
apim_logging = {
  credentials_in_key_vault = true
  body_bytes               = 8192
  frontend_body_bytes      = 0
}

# The plan identity of vending (id-aigw-plan-<env>-eus2-001) gets Key Vault Secrets User.
pipeline_identities = { lookup = true }

deny_storage_shared_key = false # Workflow Standard needs shared-key storage (exemption, ADR-0005)

# Lab lifecycle (platform ADR-0122): the gateway is destroyed after a session and rebuilt with the same
# names. Purge soft-deleted APIM and Foundry on destroy so a rebuild needn't wait 48 hours; Key Vault keeps
# purge protection and is recovered on rebuild instead. The apply identity's Contributor on the subscription
# covers the purge actions.
purge_soft_delete_on_destroy = true
