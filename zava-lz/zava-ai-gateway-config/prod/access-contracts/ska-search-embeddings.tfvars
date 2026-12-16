# Access contract: AI Search vectorisation for the staff knowledge assistant (prod) — ai-platform ADR-0029.
# The Search service calls the Azure OpenAI-compatible API (path openai) with the key and its managed
# identity's token (audience override = app-aigw-prod identifier URI, app role Model.Invoke).
# Limits: 50k tokens per minute for indexing bursts (ska ADR-0004); default monthly quota (gateway-config ADR-0002).

use_case = {
  business_unit = "ClinicalApps"
  use_case_name = "SkaSearch"
  environment   = "PROD"
}

api_name_mapping = {
  LLM = ["azure-openai-api"]
}

services = [{
  code                 = "LLM"
  endpoint_secret_name = "SKA-SEARCH-EMBEDDINGS-ENDPOINT"
  api_key_secret_name  = "SKA-SEARCH-EMBEDDINGS-KEY"

  allowed_models = ["text-embedding-3-small"]
  token_limit    = { tokens_per_minute = 50000, token_quota = 1000000, token_quota_period = "Monthly" }
  usage_events   = true

  jwt_required   = true
  required_roles = ["Model.Invoke"]
}]

product_terms = "AI Search embeddings for the staff knowledge assistant (PHI, synthetic data only)."

key_vault = { enabled = true }
foundry   = { enabled = false }

# Who may read this contract's endpoint and key secrets (Key Vault Secrets User on those two secrets only,
# ai-platform ADR-0186). The ska pipelines fetch the key at run time with their plan identity
# (ska ADR-0102); fill in its object ID once vending has created id-ska-plan-prod-eus2-001.
# secret_reader_principal_ids = {
#   ska-plan-prod = "<object ID of id-ska-plan-prod-eus2-001>"
# }
