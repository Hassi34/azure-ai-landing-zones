# stacks/onboarding, prod (one run per agent file onboarding/prod/<app>.yaml; the pipeline sets onboarding_file).

# Same list as environments/prod/apis.tfvars (scripts/check_onboarding.py fails if they differ).
model_deployments = [
  "gpt-5-mini",
  "text-embedding-3-small",
]

# The Global deployments among them (aiplz-platform environments/prod/ai-services.tfvars, sku_name GlobalStandard): a
# Global deployment may process prompts in any Azure region, so a highly_confidential app that lists one gets a
# warning from scripts/check_onboarding.py and this stack (lab compromise "PHI apps on Global deployments", ADR-048).
global_model_deployments = [
  "gpt-5-mini",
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

# Foundry prompt agents (ADR-050): onboarding files of kind foundry-project are accepted only where the Foundry
# entrance exists. The same value as apis.tfvars and aiplz-platform's environments/prod/gateway.tfvars.
foundry_agents_enabled = true
