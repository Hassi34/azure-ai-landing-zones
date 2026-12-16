# stacks/ai-services, prod (ADR-009; quota split data.py QUOTA: gpt-5-mini 500K = dev 100K + prod 300K + 100K spare,
# text-embedding-3-small 1,000K = dev 100K + prod 300K). Capacity in thousands of tokens per minute.
model_deployments = {
  "gpt-5-mini" = {
    model_name    = "gpt-5-mini"
    model_version = "2025-08-07"
    sku_name      = "GlobalStandard" # Data Zone chat quota is 0 on the trial (lab compromise "Model data processing")
    capacity      = 300
  }
  "text-embedding-3-small" = {
    model_name    = "text-embedding-3-small"
    model_version = "1"
    sku_name      = "DataZoneStandard"
    capacity      = 300
  }
}
purge_soft_deleted_on_destroy = false

# Optional Health Data Services de-identification service (ADR-048); here the service, its private endpoint and zone.
# Off in the lab. To switch it on, set true in network, ai-services and gateway .tfvars of prod together, then
# deid_enabled in aiplz-gateway-config environments/prod. Needs Microsoft.HealthDataAIServices registered (1.3).
deid_enabled = false
