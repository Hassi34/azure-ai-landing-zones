# agent-staff-assistant infra/ — prod (lab guide page 07, data.py NET["prod"]). Same code as dev, different values,
# and the same image digest dev tested (ADR-012). Non-secret values only.
# images, runtime_enabled and gateway_config_principal_id come from the pipeline as TF_VAR_*. The workload's agents are in
# agents.tf, the same in every environment.

address_space                 = "10.60.20.0/22"
subnet_container_apps_cidr    = "10.60.20.0/26"
subnet_private_endpoints_cidr = "10.60.20.64/27"
gateway_subnet_cidr           = "10.60.16.64/26" # hub snet-pe of vnet-aiplz-hub-prod-eus2

log_analytics_retention_days = 30

chat_deployment      = "gpt-5-mini"
embedding_deployment = "text-embedding-3-small"
openai_api_version   = "2024-10-21"

# The landing zone's Foundry resource, used once the workload has a Foundry agent in prod (agents.tf, aiplz-platform
# ADR-050). standard keeps agent state in this landing zone (production needs it for confidential data).
foundry_setup             = "basic"
foundry_allowed_ip_ranges = []
