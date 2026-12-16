# Staff knowledge assistant — prod (sub-ska-prod, zava-corp-phi). State key infra.tfstate in the vended
# container `prod` (ska ADR-0100). No secrets here: the access contract key arrives as
# TF_VAR_ai_gateway_subscription_key, read from the gateway Key Vault by the pipeline (ska ADR-0102).

environment = "prod"

# From the gateway's prod deployment (gateway-names): apim-aigw-prod-eus2-<sfx>, where <sfx> is the naming
# module's suffix seeded with the sub-aigw-prod subscription ID.
# TODO(owner): replace the placeholders after the first gateway apply — the plan stops until then.
ai_gateway_endpoint = "https://apim-aigw-prod-eus2-xxxx.azure-api.net"
# Identifier URI of app-aigw-prod (api://<client-id>, platform ADR-0108), from zava-platform/identity.
ai_gateway_audience = "api://00000000-0000-0000-0000-000000000000"

# The ska-assistant contract's allowed models (zava-ai-gateway-config/prod/access-contracts/ska-assistant.tfvars).
ai_gateway_models = [
  { name = "gpt-5-nano", model_name = "gpt-5-nano", model_version = "2025-08-07" },
]

# Lab toggles (platform ADR-0059): a prompt agent needs neither.
enable_container_apps         = false
enable_durable_task_scheduler = false
