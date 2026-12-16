# AI gateway prod — values every gateway stack reads (zava-ai-platform/gateway/stacks/*).
# subscription_id is NOT committed: pipelines set TF_VAR_subscription_id from the variable group
# vg-aigw-prod (ARM_SUBSCRIPTION_ID, created by subscription vending). Local run:
#   export TF_VAR_subscription_id=<sub-aigw-prod subscription ID>

workload     = "aigw"
environment  = "prod"
location     = "eastus2"   # platform ADR-0022
network_mode = "alz_spoke" # vended spoke, found by name (platform ADR-0077, ai-platform ADR-0101)

enable_telemetry = false # no AVM usage telemetry

# Healthcare tag set (platform ADR-0021); Environment and ManagedBy are set by the stacks.
tagging = {
  owner               = "AI-Platform-Ops"
  cost_center         = "ai-platform"
  application         = "ai-gateway"
  data_classification = "PHI" # PHI passes through the gateway before anonymisation
  compliance_scope    = "HIPAA"
  # criticality: null = Tier1 for prod (platform ADR-0063)
}
