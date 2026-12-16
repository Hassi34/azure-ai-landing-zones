# stacks/gateway, prod (ADR-005, ADR-006, ADR-035). gateway_config_principal_id comes from the pipeline
# (GWCFG_APPLY_PRINCIPAL_ID).
apim_sku_name       = "StandardV2_1"
apim_publisher_name = "AI platform team"
# apim_publisher_email: your admin mailbox (APIM requires one; lab.py copy writes it in); no notifications are sent
apim_publisher_email               = "john.doe@contoso.com"
apim_public_network_access_enabled = false # pass 1 still creates it open; pass 2 closes it
purge_soft_deleted_on_destroy      = false # lab-up recovers the soft-deleted service instead

# Foundry prompt agents (ADR-050): the gateway keeps public network access after pass 2 (its private endpoint stays)
# so Microsoft's managed agent inference plane reaches aiplz-gateway-config's /foundry/openai entrance (Entra token,
# caller registry, kind foundry-project); /openai answers only the prod address block. The same value as
# foundry_agents_enabled in aiplz-gateway-config environments/prod. false = a private-only gateway (T9 then expects
# Disabled).
foundry_agents_enabled = true

# Optional Health Data Services de-identification service (ADR-048); here the gateway identity's role on it.
# Off in the lab. To switch it on, set true in network, ai-services and gateway .tfvars of prod together, then
# deid_enabled in aiplz-gateway-config environments/prod. Needs Microsoft.HealthDataAIServices registered (1.3).
deid_enabled = false

# Optional per-request usage pipeline (ADR-051); here the Event Hubs logger usage-eventhub-logger and the gateway
# identity's Azure Event Hubs Data Sender role on aiplz-usage. Off in the lab. To switch it on, set true in network,
# monitoring and gateway .tfvars of prod together, then usage_pipeline_enabled in aiplz-gateway-config environments/prod.
usage_pipeline_enabled = false
