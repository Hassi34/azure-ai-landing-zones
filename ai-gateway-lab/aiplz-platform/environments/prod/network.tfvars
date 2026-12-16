# stacks/network, prod (data.py NET; ADR-019). Common inputs (subscription, tenant, environment, location, suffix)
# and gateway_config_principal_id come from the pipeline as TF_VAR_*.
address_space                 = "10.60.16.0/22"
environment_address_block     = "10.60.16.0/20"
subnet_apim_outbound_cidr     = "10.60.16.0/26"
subnet_private_endpoints_cidr = "10.60.16.64/26"

# Optional Health Data Services de-identification service (ADR-048); here its ASG and nsg-pe rule 120.
# Off in the lab. To switch it on, set true in network, ai-services and gateway .tfvars of prod together, then
# deid_enabled in aiplz-gateway-config environments/prod. Needs Microsoft.HealthDataAIServices registered (1.3).
deid_enabled = false

# Optional per-request usage pipeline (ADR-051): here snet-func (the usage ledger function), nsg-func, the Event Hubs
# private endpoint's ASG and nsg-pe rules 130-140, and the privatelink.servicebus.windows.net zone. Off in the lab. To
# switch it on, set true in network, monitoring and gateway .tfvars of prod together, then usage_pipeline_enabled in
# aiplz-gateway-config environments/prod. subnet_functions_cidr is used only then.
usage_pipeline_enabled = false
subnet_functions_cidr  = "10.60.16.128/27"
