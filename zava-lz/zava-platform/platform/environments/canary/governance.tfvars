# platform/governance — canary tree `zava-canary` (platform ADR-0068, ADR-0202).

# The canary tree tests the switch first (platform ADR-0030, ADR-0203).
policy_enforcement_mode = "DoNotEnforce"

# sub-canary is placed by vending; hierarchy settings are tenant-wide and owned by prod.
subscription_placement_enabled = false
hierarchy_settings             = null

alert_email_addresses = []

persona_group_object_ids = {}
