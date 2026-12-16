# agent-staff-assistant infra/ — dev (lab guide page 07, data.py NET["dev"]). Non-secret values only.
# images, runtime_enabled and gateway_config_principal_id come from the pipeline as TF_VAR_* (never set them here:
# -var-file would override the pipeline's values). The workload's agents are in agents.tf, the same in every
# environment.

address_space                 = "10.60.4.0/22"
subnet_container_apps_cidr    = "10.60.4.0/26"
subnet_private_endpoints_cidr = "10.60.4.64/27"
gateway_subnet_cidr           = "10.60.0.64/26" # hub snet-pe of vnet-aiplz-hub-dev-eus2

log_analytics_retention_days = 30

chat_deployment      = "gpt-5-mini"
embedding_deployment = "text-embedding-3-small"
openai_api_version   = "2024-10-21"

# The landing zone's Foundry resource, used once the workload has a Foundry agent (agents.tf, aiplz-platform ADR-050).
# To add one in dev: list your public address here for the portal and test T12, add the Foundry agent to agents.tf
# (environments = ["dev"]), apply, then onboard its project identity with a file of kind foundry-project (output
# onboarding). standard keeps agent state in this landing zone (the lab's default is basic for cost).
foundry_setup             = "basic"
foundry_allowed_ip_ranges = []
