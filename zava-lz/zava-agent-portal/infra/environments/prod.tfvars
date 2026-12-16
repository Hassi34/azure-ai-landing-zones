# Portal prod (portal ADR-0008): rg-portal-prod-eus2-001 in sub-portal, spoke from the prod pool, the prod
# gateway. Applied from main after approval on the portal-prod environment.
environment = "prod"
location    = "eastus2"

# Lab profile: scale to zero like dev (portal ADR-0108, platform ADR-0122). A hospital deployment would keep
# one replica warm (min_replicas = 1) and put Front Door Premium + WAF in front (portal ADR-0003).
backend = {
  max_replicas = 3
}
