# =============================================================================
# app-onboarding: what admits one agent to the gateway of one environment (ADR-037): its app-<app> policy fragment
# and its gateway key (gateway-key.tf, ADR-053).
#
#   The caller allow-list (on its kind's entrance only), the binding of the caller to its own gateway key, content safety and data protection settings (data
#   classification and the PII mode it decides, ADR-048), model allow-list and token limit; with the usage pipeline
#   (aiplz-platform ADR-051) the model refusal's usage event, inline.
#   kind app (a container agent in an agent landing zone) is admitted on the private /openai; kind foundry-project
#   (ADR-050) on /foundry/openai, where Microsoft's managed agent inference plane calls with the project's identity.
#   The fragment depends on nothing but the APIM instance; the apis stack's caller registry includes it (ADR-038).
#
# No network here: the landing zone the agent runs in is attached once, by its own file and state
# (modules/landing-zone-attachment, stacks/landing-zone), so the agents of one workload share one pair of peerings
# and one DNS link (aiplz-platform ADR-052).
# =============================================================================

locals {
  # The entrance each kind calls (the API policy's aiplz-entrance): only there does the fragment match the caller.
  entrances = { app = "private", "foundry-project" = "foundry" }
  entrance  = lookup(local.entrances, var.app.kind, "none")

  # Products, subscriptions and the key's secret carry the agent's name (aiplz-platform modules/naming gateway_access).
  names = {
    fragment     = "app-${var.app.name}"
    product      = "${var.gateway_access.product_prefix}${var.app.name}"
    subscription = "${var.gateway_access.subscription_prefix}${var.app.name}"
    key_secret   = "${var.gateway_access.gateway_key_name_prefix}${var.app.name}"
  }

  # The data classification decides the PII mode (ADR-048; the same table as onboarding/schema.json and
  # scripts/check_onboarding.py): the first mode is the default, the others an app may choose instead. detect forwards
  # the original text to the model, so it is a dev diagnostic, and in prod only for highly_confidential apps, which may
  # send patient data anyway. Defaults are derived here only: the onboarding stack passes a missing pii_mode as null.
  pii_modes = {
    public              = ["block", "anonymize"]
    general             = ["block", "anonymize"]
    confidential        = ["anonymize", "block"]
    highly_confidential = ["off", "anonymize", "block"]
  }
  # try(): an unknown classification is reported by var.app's validation, not as an index error here.
  default_pii_mode = try(local.pii_modes[var.app.data_protection.data_classification][0], "unknown")
  data_protection = {
    data_classification = var.app.data_protection.data_classification
    pii_mode            = coalesce(var.app.data_protection.pii_mode, local.default_pii_mode)
    detector            = var.app.data_protection.detector
    extra_categories    = var.app.data_protection.extra_categories
    log_content         = var.app.data_protection.log_content
  }

  fragment_xml = templatefile(var.fragment_template_path, {
    app                 = var.app.name
    kind                = var.app.kind
    entrance            = local.entrance
    environment         = var.environment
    owner_group         = var.app.owner_group
    object_ids          = [for c in var.app.callers : c.object_id]
    models              = var.app.models
    tokens_per_minute   = format("%d", var.app.tokens_per_minute)
    tokens_per_month    = format("%d", var.app.tokens_per_month)
    prompt_shields      = var.app.prompt_shields ? "true" : "false"
    data_classification = local.data_protection.data_classification
    pii_mode            = local.data_protection.pii_mode
    detector            = local.data_protection.detector
    extra_categories    = join(",", local.data_protection.extra_categories)
    log_content         = local.data_protection.log_content ? "true" : "false"
    usage_event         = var.usage_event_xml
    subscription        = local.names.subscription
  })
}

module "fragment" {
  source = "../policy-fragment"

  api_management_id = var.api_management_id
  name              = local.names.fragment
  description       = "Caller registry entry of ${var.app.name} (${var.environment}): onboarding/${var.environment}/${var.app.name}.yaml, aiplz-gateway-config/stacks/onboarding."
  xml               = local.fragment_xml
}
