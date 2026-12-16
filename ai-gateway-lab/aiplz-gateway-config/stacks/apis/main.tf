# =============================================================================
# stacks/apis (one state per environment, <env>/apis.tfstate): the azure-openai API at /openai (private sources only)
# and, where the environment has Foundry prompt agents, azure-openai-foundry at /foundry/openai (ADR-050); their two
# keyless backends, the shared policy fragments (PII step included, ADR-048), each API's App Insights diagnostic and
# caller registry (one include per onboarding file of its kind), and the link of each onboarded agent's product to the
# API of its kind, with the built-in all-access subscription suspended (ADR-053). Per-app objects (fragment, product,
# subscription, key) belong to stacks/onboarding (ADR-037).
#
# Apply order (pipelines, brief 5.8): every onboarding state first, then this stack, then the onboarding states
# whose file is gone are destroyed. So a new app's fragment and product exist before the registry includes the one and
# the API links the other, and a removed app's include and link are gone before its fragment and product are destroyed.
# =============================================================================

resource "terraform_data" "onboarding_contract" {
  input = local.apps

  lifecycle {
    precondition {
      condition     = length(local.contract.wrong_directory) == 0
      error_message = "onboarding_dir must be the onboarding/${var.environment} folder (got ${var.onboarding_dir})."
    }
    precondition {
      condition     = length(local.contract.unreadable) == 0
      error_message = "Not a YAML mapping: ${join(", ", local.contract.unreadable)}."
    }
    precondition {
      condition     = length(local.contract.app_not_file) == 0
      error_message = "The app field must equal the file name (<app>.yaml): ${join(", ", local.contract.app_not_file)}."
    }
    precondition {
      condition     = length(local.contract.wrong_env) == 0
      error_message = "The env field must be ${var.environment} (the folder): ${join(", ", local.contract.wrong_env)}."
    }
    precondition {
      condition     = length(local.contract.unknown_models) == 0
      error_message = "Models must be deployments of ${var.environment} (${join(", ", var.model_deployments)}): ${join(", ", local.contract.unknown_models)}."
    }
    precondition {
      condition     = length(local.contract.bad_object_ids) == 0
      error_message = "callers[].object_id must be lowercase GUIDs: ${join(", ", distinct(local.contract.bad_object_ids))}."
    }
    precondition {
      condition     = length(local.contract.duplicate_oids) == 0
      error_message = "An object ID may appear in one onboarding file per environment only: ${join(", ", local.contract.duplicate_oids)}."
    }
    precondition {
      condition     = length(local.contract.unknown_kinds) == 0
      error_message = "kind must be app or foundry-project: ${join(", ", local.contract.unknown_kinds)}."
    }
    precondition {
      condition     = length(local.contract.no_entrance) == 0
      error_message = "kind foundry-project needs the Foundry entrance, which is off in ${var.environment} (foundry_agents_enabled, ADR-050): ${join(", ", local.contract.no_entrance)}."
    }
  }
}

module "shared_fragment" {
  source   = "../../modules/policy-fragment"
  for_each = local.shared_fragments

  api_management_id = data.azurerm_api_management.this.id
  name              = each.key
  description       = each.value.description
  xml               = each.value.xml

  # APIM checks a fragment's backend references when the fragment is saved (aiplz-content-safety names
  # foundry-content-safety). Without this the first deployment saved it before the backend existed (400 "Backend with
  # id 'foundry-content-safety' could not be found").
  depends_on = [module.backend]
}

module "backend" {
  source   = "../../modules/apim-backend"
  for_each = local.backends

  api_management_id = data.azurerm_api_management.this.id
  name              = each.key
  description       = each.value.description
  url               = each.value.url
  managed_identity  = { resource = "https://cognitiveservices.azure.com" }
  circuit_breaker   = each.value.circuit_breaker
}

module "api" {
  source   = "../../modules/apim-api"
  for_each = local.apis

  api_management = {
    id                  = data.azurerm_api_management.this.id
    name                = data.azurerm_api_management.this.name
    resource_group_name = data.azurerm_api_management.this.resource_group_name
  }

  api = {
    name         = each.key
    display_name = each.value.display_name
    description  = each.value.description
    path         = each.value.path
    openapi_json = file(local.openapi_path)
    policy_xml   = local.api_policies[each.key]
  }

  app_insights_logger_name = local.names.apim_logger
  diagnostic               = local.diagnostic
  subscription_key_name    = module.naming.gateway_access.key_header

  # APIM validates fragment and backend references when the policy is saved.
  policy_depends_on = concat(
    [for f in module.shared_fragment : f.id],
    [for b in module.backend : b.id],
  )
}

# ------------------------------------------------------------------ gateway keys (ADR-053)
# Each onboarded agent's product (aiplz-<app>, created with its subscription by its onboarding state) opens the API of
# its kind only: a container agent's key works on /openai, a Foundry project's on /foundry/openai.
resource "azurerm_api_management_product_api" "gateway_access" {
  for_each = local.product_apis

  product_id          = each.value.product
  api_name            = module.api[each.value.api].name
  api_management_name = data.azurerm_api_management.this.name
  resource_group_name = data.azurerm_api_management.this.resource_group_name
}

# APIM's built-in all-access subscription (ID master, "Built-in all-access subscription": confirmed on the first
# deployment) opens every API with a key no onboarding file owns. The app fragments refuse it anyway (its ID is no app's
# subscription: 403 subscription_mismatch); suspended, it opens nothing. Not deleted: it is APIM's own.
# A PATCH of its state alone (Subscription - Update; If-Match * accepts any version): its scope is the whole service,
# which a PUT may not set (400 "Subscription scope should be one of '/apis', ..."), so azapi_update_resource (read,
# merge, PUT) failed on the first deployment. An action has no read: the PATCH runs when this stack creates it, so at
# every lab-up, and a manual reactivation stays until the next one.
resource "azapi_resource_action" "all_access_subscription" {
  count = var.all_access_subscription_id == null ? 0 : 1

  type        = "Microsoft.ApiManagement/service/subscriptions@2024-05-01"
  resource_id = "${data.azurerm_api_management.this.id}/subscriptions/${var.all_access_subscription_id}"
  method      = "PATCH"
  headers     = { "If-Match" = "*" }

  body = {
    properties = {
      state = "suspended"
    }
  }
}
