# Access contract: staff knowledge assistant agents (prod). One file = one use case = one state
# (key access-contracts/ska-assistant.tfstate). PHI workload: needs AI-Platform-Ops AND Security-Ops
# approval (gateway-config ADR-0003). Limits: ska ADR-0004 (dev 10k TPM / 1M, prod 20k TPM / 2M a month).
#
# Callers: the assistant's Foundry managed agents (Foundry APIM connection, ProjectManagedIdentity) and its
# Hosted Agents (from code) — ai-platform ADR-0029. Each caller identity gets the app role Model.Invoke on
# app-aigw-prod through zava-platform/identity/assignments; tokens use audience api://<client-id>.

use_case = {
  business_unit = "ClinicalApps"
  use_case_name = "SkaAssistant"
  environment   = "PROD"
}

api_name_mapping = {
  LLM = ["universal-llm-api", "azure-openai-api"]
}

services = [{
  code                 = "LLM"
  endpoint_secret_name = "SKA-ASSISTANT-LLM-ENDPOINT"
  api_key_secret_name  = "SKA-ASSISTANT-LLM-KEY"

  allowed_models = ["gpt-5-nano"]
  token_limit    = { tokens_per_minute = 20000, token_quota = 2000000, token_quota_period = "Monthly" }
  usage_events   = true # showback per contract (ai-platform ADR-0016)

  # Key AND Entra token with the app role, always (ai-platform ADR-0011).
  jwt_required   = true
  required_roles = ["Model.Invoke"]
}]

product_terms = "Staff knowledge assistant (PHI, synthetic data only). Prompts are anonymised and checked by Azure AI Content Safety at the gateway."

key_vault = { enabled = true } # endpoint + key secrets in the gateway Key Vault (write-only)

# The connection lives in the assistant's own Foundry project, created by its landing zone
# (agent-landing-zone template), not here: one owner per connection.
foundry = { enabled = false }

# Who may read this contract's endpoint and key secrets (Key Vault Secrets User on those two secrets only,
# ai-platform ADR-0186). The ska pipelines fetch the key at run time with their plan identity
# (ska ADR-0102); fill in its object ID once vending has created id-ska-plan-prod-eus2-001.
# secret_reader_principal_ids = {
#   ska-plan-prod = "<object ID of id-ska-plan-prod-eus2-001>"
# }
