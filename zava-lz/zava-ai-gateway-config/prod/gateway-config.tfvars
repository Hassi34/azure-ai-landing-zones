# AI gateway gateway-config stack (prod): named values, shared policy fragments, service APIs.

# Entra JWT validation for every contract (ai-platform ADR-0011): the gateway app app-aigw-prod of
# zava-platform/identity is found by display name (plan/apply identities need Graph
# Application.Read.All). Audience = its identifier URI api://<client-id>.
entra_auth = {
  enabled = true
}

# PII (Azure AI Language) and Azure AI Content Safety through the Foundry account; they can't be
# switched off: the LLM API policies run them for every contract (ai-platform ADR-0009, ADR-0012, ADR-0031).
features = {
  pii_redaction         = true
  pii_anonymization     = true
  content_safety        = true
  azure_ai_search       = false
  document_intelligence = false
  mcp_sample            = false
  api_center_onboarding = true # register the gateway's APIs in API Center (ai-platform ADR-0014)
}
pii_service            = { source = "foundry" }
content_safety_service = { source = "foundry" }

# ai-platform ADR-0103: anonymise every detected category (dates and ages are PHI under HIPAA);
# block medium and high harm (the Azure OpenAI default filter level), prompt shields, check answers too.
llm_safety = {
  pii_confidence_threshold = 0.8
  pii_category_exclusions  = []
  pii_detection_language   = "en"
  output_type              = "FourSeverityLevels"
  threshold                = 4
  shield_prompt            = true
  enforce_on_completions   = true
}

semantic_cache = { enabled = false } # ai-platform ADR-0013
usage_events   = { record_key_rejections = false }
