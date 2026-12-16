# =============================================================================
# stacks/onboarding (one state per agent per environment, <env>/onboarding/<app>.tfstate): everything that admits one
# agent, read from onboarding/<env>/<app>.yaml (ADR-037): the app-<app> policy fragment (caller allow-list on its kind's
# entrance, the binding to its own gateway key, content safety and data protection settings, model allow-list, token
# limit) and its gateway key (ADR-053): the product and subscription aiplz-<app>, the key rotated every 60 days and
# delivered to the landing zone's Key Vault (kind app) or the project's gateway connection (kind foundry-project). The
# agent's data classification decides its PII mode (ADR-048). No network: a kind app agent names its landing zone, which its own
# file and state attach once for all the workload's agents (stacks/landing-zone, aiplz-platform ADR-052); this root
# checks that the landing zone exists, has the agent's owner and is on the agent's side of the PHI boundary.
# A Foundry project (kind foundry-project, ADR-050) has no network at all; it names its workload's landing zone, whose
# Foundry account holds the project.
# Changing an agent's limits or callers touches only this state. The apis stack's caller registry includes the
# fragment; pipelines apply the landing-zone states, then this root, then the apis stack.
# =============================================================================

resource "terraform_data" "onboarding_contract" {
  count = local.file_present ? 1 : 0

  input = {
    app  = local.app_from_file
    file = basename(var.onboarding_file)
  }

  lifecycle {
    precondition {
      condition     = local.contract.mapping && local.contract.known_keys
      error_message = "${var.onboarding_file}: must be a YAML mapping with only the keys of onboarding/schema.json (app, kind, env, owner_group, data_origin, callers, landing_zone, models, limits, content_safety, data_protection, key_generation)."
    }
    precondition {
      condition     = local.contract.kind
      error_message = "${var.onboarding_file}: kind must be app (a container agent in an agent landing zone, the default) or foundry-project (a Foundry project's prompt agents, ADR-050)."
    }
    precondition {
      condition     = local.contract.foundry_entrance
      error_message = "${var.onboarding_file}: kind foundry-project needs the Foundry entrance, which is off in ${var.environment} (foundry_agents_enabled in environments/${var.environment}/onboarding.tfvars and the platform's gateway.tfvars; ADR-050)."
    }
    precondition {
      condition     = local.contract.app_name && local.contract.app_is_file
      error_message = "${var.onboarding_file}: the file name must be <app>.yaml (2-40 lowercase letters, digits, single hyphens) and the app field must equal it."
    }
    precondition {
      condition     = local.contract.env_is_folder
      error_message = "${var.onboarding_file}: the env field and the folder must both be ${var.environment}."
    }
    precondition {
      condition     = local.contract.owner_group && local.contract.synthetic_only
      error_message = "${var.onboarding_file}: owner_group must be an Entra group name (grp-...) and data_origin must be synthetic (the lab handles synthetic data only)."
    }
    precondition {
      condition     = local.contract.callers
      error_message = "${var.onboarding_file}: callers must list 1-10 managed identities, each with a name and a distinct lowercase object ID (the object ID, not the client ID; not the placeholder)."
    }
    precondition {
      condition     = local.contract.no_network
      error_message = "${var.onboarding_file}: an agent file has no network block: the landing zone's own file (onboarding/${var.environment}/landing-zones/<landing_zone>.yaml) attaches its VNet, once for all its agents${local.doc.kind == "foundry-project" ? ", and a foundry-project's agents call the public Foundry entrance (ADR-050)" : ""} (ADR-052)."
    }
    precondition {
      condition     = local.contract.landing_zone
      error_message = "${var.onboarding_file}: landing_zone is required: the workload code of the agent's landing zone (2-6 lowercase letters or digits, starting with a letter; ADR-052)${local.doc.kind == "foundry-project" ? ", whose Foundry account holds the project (ADR-053)" : ""}."
    }
    precondition {
      condition     = local.contract.foundry_project
      error_message = "${var.onboarding_file}: a foundry-project has exactly one caller, its project: proj-agent-${coalesce(local.doc.landing_zone, "<landing_zone>")}-<agent code>-${var.environment} with the project's managed identity object ID. Its gateway connection is written to that project (ADR-053)."
    }
    precondition {
      condition     = local.contract.key_generation
      error_message = "${var.onboarding_file}: key_generation must be a positive integer; raise it to roll the agent's gateway key now (ADR-053)."
    }
    precondition {
      condition     = local.contract.landing_zone_file
      error_message = "${var.onboarding_file}: landing zone ${coalesce(local.doc.landing_zone, "-")} has no file ${local.landing_zone_path}: attach the landing zone first (its own onboarding file), and never remove it while an agent names it (ADR-052)."
    }
    precondition {
      condition     = local.contract.same_owner
      error_message = "${var.onboarding_file}: owner_group ${local.doc.owner_group} differs from landing zone ${coalesce(local.doc.landing_zone, "-")}'s ${local.landing_zone.owner_group}: one workload, one owner; another team's agent gets its own landing zone (ADR-052)."
    }
    precondition {
      condition     = local.contract.phi_boundary
      error_message = "${var.onboarding_file}: ${local.doc.data_classification} data may not run in landing zone ${coalesce(local.doc.landing_zone, "-")}, whose data_boundary is ${local.landing_zone.data_boundary}: highly_confidential agents (PHI) belong in a phi landing zone, every other classification in a non-phi one; PHI and non-PHI agents never share a landing zone (ADR-052)."
    }
    precondition {
      condition     = local.contract.models
      error_message = "${var.onboarding_file}: models must list deployments of ${var.environment} (${join(", ", var.model_deployments)}), each once."
    }
    precondition {
      condition     = local.contract.limits
      error_message = "${var.onboarding_file}: limits.tokens_per_minute and limits.tokens_per_month must be positive integers, the monthly quota at least the per-minute limit."
    }
    precondition {
      condition     = local.contract.content_safety
      error_message = "${var.onboarding_file}: content_safety.prompt_shields must be true or false."
    }
    precondition {
      condition     = local.contract.data_protection
      error_message = "${var.onboarding_file}: data_protection is required and may hold data_classification, pii_mode (anonymize, block, detect or off), detector (language or deid), extra_categories (Age, Date, Hospital, Organization, Profession, each once) and log_content (true or false)."
    }
    precondition {
      condition     = local.contract.data_classification
      error_message = "${var.onboarding_file}: data_protection.data_classification is required: public, general, confidential or highly_confidential (Microsoft Purview's default sensitivity labels; it decides the PII mode, ADR-048)."
    }
    precondition {
      condition     = local.contract.detector_available
      error_message = "${var.onboarding_file}: data_protection.detector deid needs the de-identification service, which is off in ${var.environment} (deid_enabled in environments/${var.environment}/onboarding.tfvars and the platform's tfvars; ADR-048)."
    }
    precondition {
      condition     = local.contract.deid_categories
      error_message = "${var.onboarding_file}: data_protection.extra_categories Hospital, Organization and Profession are found by the de-identification service only: they need detector deid (ADR-048)."
    }
    precondition {
      condition     = local.contract.pii_mode_allowed
      error_message = "${var.onboarding_file}: data_protection.pii_mode ${coalesce(local.doc.pii_mode, "-")} is not allowed for ${local.doc.data_classification} data in ${var.environment}: allowed ${join(", ", local.allowed_pii_modes)}, the first is the default (detect forwards the original text, so prod allows it for highly_confidential data only; ADR-048)."
    }
  }
}

module "app" {
  source = "../../modules/app-onboarding"
  count  = local.attach ? 1 : 0

  environment = var.environment
  app = {
    name              = local.doc.app
    kind              = local.doc.kind
    owner_group       = local.doc.owner_group
    callers           = local.doc.callers
    models            = local.doc.models
    tokens_per_minute = local.doc.tokens_per_minute
    tokens_per_month  = local.doc.tokens_per_month
    prompt_shields    = local.doc.prompt_shields
    data_protection = {
      data_classification = local.doc.data_classification
      pii_mode            = local.doc.pii_mode
      detector            = local.doc.detector
      extra_categories    = local.doc.extra_categories
      log_content         = local.doc.log_content
    }
    key_generation = coalesce(local.doc.key_generation, 1)
  }

  api_management_id      = data.azurerm_api_management.this.id
  fragment_template_path = "${local.repo_root}/policies/app-fragment.xml.tftpl"
  usage_event_xml        = local.usage_event

  # The gateway key (ADR-053).
  gateway_access     = module.naming.gateway_access
  key_vault_id       = local.key_vault_id
  foundry_connection = local.foundry_connection
}

# The landing zone's own names (aiplz-platform modules/naming with its workload code): its Key Vault and Foundry
# account. Null unless the file is attached.
module "landing_zone_naming" {
  source = "git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/naming?ref=v1.0.0"

  subscription_id = var.subscription_id
  environment     = var.environment
  location        = var.location
  suffix          = var.name_suffix
  workload_code   = local.attach ? local.doc.landing_zone : null
}
