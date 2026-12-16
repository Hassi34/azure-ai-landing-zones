# TFLint: the same rules locally (make lint) and in CI. Run per configuration directory:
#   tflint --chdir=<dir> --config="$(git rev-parse --show-toplevel)/.tflint.hcl"
config {
  call_module_type = "local"
  force            = false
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

rule "terraform_documented_variables" { enabled = true }
rule "terraform_documented_outputs" { enabled = true }
rule "terraform_typed_variables" { enabled = true }
rule "terraform_unused_declarations" { enabled = true }
rule "terraform_naming_convention" { enabled = true }

# Roots pin providers their child modules use, so a provider can be required without a resource in the root itself.
rule "terraform_unused_required_providers" { enabled = false }
