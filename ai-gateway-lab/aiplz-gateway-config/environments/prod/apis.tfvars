# stacks/apis, prod. Non-secret values only; subscription, tenant, environment, location and suffix come from the
# pipeline (TF_VAR_*), onboarding_dir is set by the pipeline (absolute path of onboarding/prod).

# Model deployments of the prod Foundry account (aiplz-platform/stacks/ai-services; data.py RES). Onboarding files may
# list only these. scripts/check_onboarding.py reads this list: keep it one line per name inside the brackets.
model_deployments = [
  "gpt-5-mini",
  "text-embedding-3-small",
]

# The Azure Health Data Services de-identification service (ADR-048): off in the lab. Set true only together with
# deid_enabled in aiplz-platform's environments/prod/{network,ai-services,gateway}.tfvars, after the platform CD has
# created it; then an onboarding file may choose detector: deid. Same value in apis.tfvars and onboarding.tfvars.
deid_enabled = false

# The per-request usage pipeline (aiplz-platform ADR-051): off in the lab. Set true only together with
# usage_pipeline_enabled in aiplz-platform's environments/prod/{network,monitoring,gateway}.tfvars, after the platform CD
# has created the event hub and the gateway's logger; then every call leaves one usage event (counts and metadata).
# Same value in apis.tfvars and onboarding.tfvars (scripts/check_onboarding.py).
usage_pipeline_enabled = false

# Foundry prompt agents (ADR-050): the azure-openai-foundry API at /foundry/openai for onboarding files of kind
# foundry-project. The same value as aiplz-platform's environments/prod/gateway.tfvars foundry_agents_enabled (which
# opens the gateway's public access) and as onboarding.tfvars here. false = a private-only gateway, no Foundry entrance.
foundry_agents_enabled = true

# The prod address block (aiplz-platform environment_address_block: the hub and every landing zone VNet). With
# public access on, /openai answers 403 private_access_only to any other source that did not come through the private
# endpoint.
private_source_ranges = [
  "10.60.16.0/20",
]

# Policy 4: Prompt Shields always; harm categories blocked from severity 4 (of 0, 2, 4, 6).
content_safety = {
  output_type       = "FourSeverityLevels"
  categories        = { Hate = 4, SelfHarm = 4, Sexual = 4, Violence = 4 }
  check_completions = false
}

diagnostic_sampling_percentage = 100
