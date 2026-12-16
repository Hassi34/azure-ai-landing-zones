# tflint configuration for infra/ (same rules as zava-platform/.tflint.hcl, platform ADR-0018).
# Run from infra/: tflint --config="$PWD/../.tflint.hcl"
config {
  # Lint the local template where it is called; registry modules are linted upstream.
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

rule "terraform_documented_variables" { enabled = true }
rule "terraform_documented_outputs" { enabled = true }
rule "terraform_typed_variables" { enabled = true }
rule "terraform_unused_declarations" { enabled = true }
rule "terraform_naming_convention" { enabled = true }
