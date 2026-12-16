# stacks/monitoring, prod (guide page 10).
log_analytics_retention_days = 30
action_group_enabled         = false # the lab's alerts are the budget's (ADR-021)
showback_workbook_enabled    = true

# Optional per-request usage pipeline (ADR-051): Event Hubs (Standard, 1 TU, private endpoint only), the usage ledger
# function and AiplzUsage_CL in this workspace (365 days), plus the workbook's "Per-request usage" tab. Off in the lab
# (about $30 a month while on). To switch it on, set true in network, monitoring and gateway .tfvars of prod together,
# then usage_pipeline_enabled in aiplz-gateway-config environments/prod.
usage_pipeline_enabled     = false
usage_event_retention_days = 7
usage_table_retention_days = 365
