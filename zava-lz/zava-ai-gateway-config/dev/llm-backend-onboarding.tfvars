# AI gateway llm-backend-onboarding stack (dev): LLM backends derived from the Foundry deployments,
# routing, and the two LLM APIs: Universal LLM (path models) and Azure OpenAI-compatible (path openai).

inference_api_type = "OpenAIV1"

# The optional LLM APIs stay off: they would bypass anonymisation and content safety (ai-platform ADR-0031).
features = {
  unified_ai_api        = false
  ai_model_inference    = false
  openai_realtime       = false
  api_center_onboarding = true
}

# What the LLM APIs log to the AI trace workspace (ai-platform ADR-0010, ADR-0028, ADR-0102).
llm_logging = {
  messages              = "all" # ADR-0028 test: prove the built-in LLM log holds the anonymised prompt (synthetic data only)
  anonymised_body_bytes = 8192
}

# Search embeddings adapter for AI Search's custom Web API skill and vectorizer (ai-platform ADR-0188, ska ADR-0121).
# Off until AI Search has a network entry to this gateway (ska hand-over item 2, needs Security-Ops approval);
# then turn it on in the same change. allowed_source_ranges only when APIM sees AI Search's own addresses.
# search_embeddings_adapter = {
#   enabled               = true
#   allowed_source_ranges = [] # AzureCognitiveSearch service tag ranges (IPv4 CIDRs)
# }
