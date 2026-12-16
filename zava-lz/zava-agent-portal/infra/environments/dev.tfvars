# Portal dev (portal ADR-0008): rg-portal-dev-eus2-001 in sub-portal, spoke from the non-prod pool, the dev
# gateway. No subscription IDs or client IDs: everything is found by name (portal ADR-0111). The pipeline
# runs with vg-portal-dev (ARM_SUBSCRIPTION_ID = sub-portal).
environment = "dev"
location    = "eastus2"

# Defaults: scale to zero, at most two replicas of 0.25 vCPU / 0.5 GiB (portal ADR-0108).
backend = {}
