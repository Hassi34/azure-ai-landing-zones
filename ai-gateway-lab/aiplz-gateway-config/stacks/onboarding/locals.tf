locals {
  repo_root = "${path.module}/../.."

  # The usage event the app fragment sends before its model refusal (aiplz-platform ADR-051), rendered exactly as
  # stacks/apis renders it for the aiplz-usage-event fragment; "" where the environment has the pipeline off.
  usage_event = var.usage_pipeline_enabled ? trimspace(templatefile("${local.repo_root}/policies/usage-event.xml.tftpl", {
    logger_id = local.names.usage_pipeline.apim_logger
  })) : ""

  # ------------------------------------------------------------------ the onboarding file
  file_present  = fileexists(var.onboarding_file)
  app_from_file = trimsuffix(basename(var.onboarding_file), ".yaml")
  raw           = local.file_present ? try(yamldecode(file(var.onboarding_file)), null) : null
  is_mapping    = can(keys(local.raw))

  # Read defensively: a broken file must report through the contract preconditions, not as an evaluation error.
  doc = {
    app               = try(tostring(local.raw.app), "")
    kind              = try(tostring(local.raw.kind), "app")
    env               = try(tostring(local.raw.env), "")
    owner_group       = try(tostring(local.raw.owner_group), "")
    data_origin       = try(tostring(local.raw.data_origin), "")
    callers           = try([for c in local.raw.callers : { name = tostring(c.name), object_id = tostring(c.object_id) }], [])
    landing_zone      = try(tostring(local.raw.landing_zone), null)
    models            = try([for m in local.raw.models : tostring(m)], [])
    tokens_per_minute = try(local.raw.limits.tokens_per_minute, null)
    tokens_per_month  = try(local.raw.limits.tokens_per_month, null)
    prompt_shields    = try(local.raw.content_safety.prompt_shields, null)
    # data_protection (ADR-048): the classification is required; a missing pii_mode, extra_categories or log_content is
    # null here and takes the module's default (the module alone derives the mode from the classification).
    data_classification = try(tostring(local.raw.data_protection.data_classification), "")
    # yamldecode reads an unquoted off as false (YAML 1.1 booleans), the schema and CI as the string "off".
    pii_mode         = try(local.raw.data_protection.pii_mode == false ? "off" : tostring(local.raw.data_protection.pii_mode), null)
    detector         = try(tostring(local.raw.data_protection.detector), null)
    extra_categories = try([for c in local.raw.data_protection.extra_categories : tostring(c)], null)
    log_content      = try(local.raw.data_protection.log_content, null)
    # ADR-053: raise it to roll the agent's gateway key now (default 1).
    key_generation = try(local.raw.key_generation, null)
  }
  data_protection_keys = try(keys(local.raw.data_protection), [])

  # The modes each data classification allows (ADR-048; the same table as onboarding/schema.json and the module,
  # which also picks the default). detect forwards the original text: dev only, or prod for highly_confidential.
  pii_modes = {
    public              = ["block", "anonymize"]
    general             = ["block", "anonymize"]
    confidential        = ["anonymize", "block"]
    highly_confidential = ["off", "anonymize", "block"]
  }
  allowed_pii_modes = concat(
    lookup(local.pii_modes, local.doc.data_classification, []),
    var.environment == "dev" || local.doc.data_classification == "highly_confidential" ? ["detect"] : []
  )

  guid_pattern = "^[0-9a-f]{8}-([0-9a-f]{4}-){3}[0-9a-f]{12}$"

  # ------------------------------------------------------------------ the landing zone (ADR-052)
  # The agent's landing zone, attached by its own file next to this one (stacks/landing-zone). Read here only to hold
  # the workload's boundaries: one owner, one side of the PHI boundary (highly_confidential <=> phi).
  landing_zone_path = "${dirname(var.onboarding_file)}/landing-zones/${coalesce(local.doc.landing_zone, "-")}.yaml"
  landing_zone_raw  = local.doc.landing_zone != null && fileexists(local.landing_zone_path) ? try(yamldecode(file(local.landing_zone_path)), null) : null
  landing_zone = {
    owner_group   = try(tostring(local.landing_zone_raw.owner_group), "")
    data_boundary = try(tostring(local.landing_zone_raw.data_boundary), "")
  }
  # The side of the PHI boundary the agent's classification puts it on.
  agent_boundary = local.doc.data_classification == "highly_confidential" ? "phi" : "non-phi"

  # Strict types, as the JSON schema: "5000" or "true" in quotes are strings, not a number or a boolean.
  is_integer = { for k in ["tokens_per_minute", "tokens_per_month"] : k => try(local.doc[k] == floor(local.doc[k]), false) }

  # ------------------------------------------------------------------ the contract (onboarding/schema.json, brief 5.8)
  contract = {
    mapping = local.is_mapping
    # network is a known key on purpose: its own rule (no_network) says why it is refused.
    known_keys = length(setsubtract(try(keys(local.raw), []), ["app", "kind", "env", "owner_group", "data_origin", "callers", "landing_zone", "network", "models", "limits", "content_safety", "data_protection", "key_generation"])) == 0
    # kind (ADR-050): app, the default, or foundry-project, which only an environment with the Foundry entrance accepts.
    kind             = contains(["app", "foundry-project"], local.doc.kind)
    foundry_entrance = local.doc.kind != "foundry-project" || var.foundry_agents_enabled
    app_name         = can(regex("^[a-z][a-z0-9]*(-[a-z0-9]+)*$", local.app_from_file)) && length(local.app_from_file) >= 2 && length(local.app_from_file) <= 40
    app_is_file      = local.doc.app == local.app_from_file
    env_is_folder    = local.doc.env == var.environment && basename(dirname(var.onboarding_file)) == var.environment
    owner_group      = can(regex("^grp-[a-z0-9]+(-[a-z0-9]+)*$", local.doc.owner_group))
    synthetic_only   = local.doc.data_origin == "synthetic"
    callers = (
      length(local.doc.callers) >= 1 && length(local.doc.callers) <= 10 &&
      alltrue([for c in local.doc.callers : can(regex(local.guid_pattern, c.object_id)) && c.object_id != "00000000-0000-0000-0000-000000000000"]) &&
      length(distinct([for c in local.doc.callers : c.object_id])) == length(local.doc.callers) &&
      alltrue([for c in local.doc.callers : can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$", c.name))])
    )
    # No agent carries a network block: its landing zone's file attaches the VNet, once for all its agents (ADR-052).
    no_network = !contains(try(keys(local.raw), []), "network")
    # Every agent names its landing zone: a container agent runs in it, a Foundry project lives in its Foundry account
    # (ADR-053: the onboarding state writes the project's gateway connection). Nothing is peered for a foundry-project.
    landing_zone = local.doc.landing_zone != null && can(regex("^[a-z][a-z0-9]{1,5}$", local.doc.landing_zone))
    # A foundry-project's one caller is its project (proj-agent-<landing zone>-<agent code>-<env>, aiplz-platform
    # modules/naming): its managed identity calls, and its gateway connection carries the key (ADR-053).
    foundry_project = local.doc.kind != "foundry-project" || (
      length(local.doc.callers) == 1 &&
      can(regex("^proj-agent-${coalesce(local.doc.landing_zone, "-")}-[a-z][a-z0-9]{1,7}-${var.environment}$", local.doc.callers[0].name))
    )
    # ADR-053: a positive integer when present (a quoted number is a string).
    key_generation = !contains(try(keys(local.raw), []), "key_generation") || try(local.doc.key_generation >= 1 && local.doc.key_generation == floor(local.doc.key_generation), false)
    # Judged for a well-formed name only (the rule above reports the others).
    landing_zone_file = local.doc.landing_zone == null || !can(regex("^[a-z][a-z0-9]{1,5}$", local.doc.landing_zone)) || can(keys(local.landing_zone_raw))
    # Judged only when the landing zone's file was read (the rules above report a missing one) and, for the boundary,
    # for a known classification and boundary.
    same_owner = local.landing_zone_raw == null || local.landing_zone.owner_group == local.doc.owner_group
    phi_boundary = (
      local.landing_zone_raw == null || !contains(["public", "general", "confidential", "highly_confidential"], local.doc.data_classification) ||
      !contains(["phi", "non-phi"], local.landing_zone.data_boundary) || local.landing_zone.data_boundary == local.agent_boundary
    )
    models = (
      length(local.doc.models) >= 1 && length(distinct(local.doc.models)) == length(local.doc.models) &&
      length(setsubtract(local.doc.models, var.model_deployments)) == 0
    )
    limits = (
      local.is_integer.tokens_per_minute && local.is_integer.tokens_per_month &&
      try(local.doc.tokens_per_minute >= 1 && local.doc.tokens_per_month >= local.doc.tokens_per_minute, false)
    )
    content_safety = try(local.doc.prompt_shields == true || local.doc.prompt_shields == false, false)
    # A mapping whose keys are each valid: pii_mode one of four, detector language or deid, extra_categories from the
    # opt-in list once each, log_content a real boolean (the classification has its own rules below). Each part is
    # wrapped in try(): Terraform evaluates both sides of &&.
    data_protection = (
      can(keys(local.raw.data_protection)) &&
      length(setsubtract(local.data_protection_keys, ["data_classification", "pii_mode", "detector", "extra_categories", "log_content"])) == 0 &&
      (!contains(local.data_protection_keys, "detector") || try(contains(["language", "deid"], local.doc.detector), false)) &&
      (!contains(local.data_protection_keys, "pii_mode") || try(contains(["anonymize", "block", "detect", "off"], local.doc.pii_mode), false)) &&
      (!contains(local.data_protection_keys, "extra_categories") || try(
        length(setsubtract(local.raw.data_protection.extra_categories, ["Age", "Date", "Hospital", "Organization", "Profession"])) == 0 &&
        length(distinct(local.raw.data_protection.extra_categories)) == length(local.raw.data_protection.extra_categories),
      false)) &&
      (!contains(local.data_protection_keys, "log_content") || try(local.raw.data_protection.log_content == true || local.raw.data_protection.log_content == false, false))
    )
    data_classification = contains(keys(local.pii_modes), local.doc.data_classification)
    # The de-identification service exists only where the platform switched it on (deid_enabled, ADR-048), and only
    # it reports Hospital, Organization and Profession.
    detector_available = local.doc.detector != "deid" || var.deid_enabled
    deid_categories    = local.doc.detector == "deid" || length(setintersection(local.doc.extra_categories == null ? [] : local.doc.extra_categories, ["Hospital", "Organization", "Profession"])) == 0
    # Judged only for a known classification and mode (the rules above report the others); no mode is the default.
    pii_mode_allowed = try(
      !contains(keys(local.pii_modes), local.doc.data_classification) ||
      !contains(["anonymize", "block", "detect", "off"], local.doc.pii_mode) ||
      contains(local.allowed_pii_modes, local.doc.pii_mode),
    true)
  }
  contract_ok = local.file_present && alltrue(values(local.contract))

  # Attach only a valid file; a missing file is an offboarding and plans the removal of everything below.
  attach = local.contract_ok

  # ------------------------------------------------------------------ the gateway key's destination (ADR-053)
  # The landing zone's names (null unless attaching): its Key Vault for a container agent's key, its Foundry account
  # for a Foundry project's gateway connection. IDs are composed, not read: the workload's repository applies first.
  landing_zone_names = module.landing_zone_naming.landing_zone
  landing_zone_rg_id = try("/subscriptions/${var.subscription_id}/resourceGroups/${local.landing_zone_names.resource_group}", null)
  key_vault_id       = local.doc.kind == "app" ? try("${local.landing_zone_rg_id}/providers/Microsoft.KeyVault/vaults/${local.landing_zone_names.key_vault}", null) : null
  foundry_connection = local.doc.kind == "foundry-project" ? try({
    project_id            = "${local.landing_zone_rg_id}/providers/Microsoft.CognitiveServices/accounts/${local.landing_zone_names.foundry_account}/projects/${local.doc.callers[0].name}"
    name                  = local.landing_zone_names.foundry_gateway_connection
    target                = "https://${local.names.apim_host}/foundry/openai"
    audience              = local.names.gateway_audience
    inference_api_version = var.foundry_inference_api_version
  }, null) : null
}
