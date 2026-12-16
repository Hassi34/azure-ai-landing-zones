# Canary runs governance only (platform ADR-0202). The platform subscription is the shared one: canary
# policies send logs to its workspace and DNS records to its zones. sub-canary itself is placed by vending.
environment = "canary"
location    = "eastus2"

subscription_ids = {
  platform = "22222222-2222-4222-8222-222222222222"
}
