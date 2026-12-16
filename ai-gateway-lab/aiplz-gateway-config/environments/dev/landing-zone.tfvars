# stacks/landing-zone, dev (one run per onboarding/dev/landing-zones/<landing_zone>.yaml; the pipeline sets
# landing_zone_file).

# The dev address block (data.py NET): nsg-pe admits landing zone traffic from it only (brief 5.10), so every landing
# zone VNet must lie inside it. One of apis.tfvars' private_source_ranges (scripts/check_onboarding.py).
allowed_app_address_space = "10.60.0.0/20"
