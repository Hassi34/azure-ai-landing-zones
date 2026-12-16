# tflint configuration for infra/ (platform ADR-0018): same rule sets and versions as zava-platform.
config {
  call_module_type = "local"
}

plugin "terraform" {
  enabled = true
  preset  = "recommended"
}

plugin "azurerm" {
  enabled = true
  version = "0.33.0"
  source  = "github.com/terraform-linters/tflint-ruleset-azurerm"
}

# prevent_destroy can't be conditional, so it would block the lab's daily teardown (platform ADR-0122).
# Cosmos DB is protected instead by the plan stage's delete guard (platform ADR-0131): a plan that deletes
# it fails unless the run sets allowProtectedDeletes (portal ADR-0116). Same choice as the gateway.
rule "azurerm_resources_missing_prevent_destroy" {
  enabled = false
}
