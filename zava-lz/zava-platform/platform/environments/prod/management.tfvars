# platform/management — central workspace, alerts, budget (prod only, platform ADR-0202).

log_analytics = {
  retention_in_days          = 90   # platform ADR-0045
  daily_quota_gb             = 1    # lab cost guard (platform ADR-0210)
  internet_ingestion_enabled = true # until every resource joins the AMPLS (ADR-0071)
  internet_query_enabled     = true
  audit_total_retention_days = 2191 # six years (ADR-0072)
}

# Tenant diagnostic setting for Entra AuditLogs: an administrator applies it once (platform ADR-0211).
enable_entra_audit_export = false

alert_email_addresses = []
budget_amount         = 420 # platform ADR-0120
