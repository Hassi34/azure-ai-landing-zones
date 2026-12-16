# Common to all three platform roots (pipelines pass this file plus <root>.tfvars) — platform ADR-0200.
environment = "prod"
location    = "eastus2"

# sub-platform (free trial "Azure subscription 1", renamed) — platform ADR-0120.
subscription_ids = {
  platform = "22222222-2222-4222-8222-222222222222"
}
