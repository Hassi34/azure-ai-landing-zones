# stacks/landing-zone, prod (one run per onboarding/prod/landing-zones/<landing_zone>.yaml; the pipeline sets
# landing_zone_file).

# The prod address block (data.py NET): nsg-pe admits landing zone traffic from it only (brief 5.10), so every landing
# zone VNet must lie inside it. One of apis.tfvars' private_source_ranges (scripts/check_onboarding.py).
allowed_app_address_space = "10.60.16.0/20"
