locals {
  repo_root    = "${path.module}/../.."
  policies_dir = "${local.repo_root}/policies"
  openapi_path = "${local.repo_root}/apis/azure-openai/openapi-2024-10-21-minimal.json"

  api = {
    name                    = "azure-openai"
    path                    = "openai"
    chat_url_template       = "/deployments/{deployment-id}/chat/completions"
    embeddings_url_template = "/deployments/{deployment-id}/embeddings"
  }

  # ------------------------------------------------------------------ the entrances (ADR-050)
  # One template, one set of fragments, two APIs. private: azure-openai at /openai for apps in agent landing zones,
  # reachable from the platform's network only. foundry: azure-openai-foundry at /foundry/openai, only where the
  # environment has Foundry prompt agents (foundry_agents_enabled, the platform's switch that opens the gateway's
  # public access): the agents' model calls come from Microsoft's managed agent inference plane, over the internet,
  # with the Foundry project's managed identity token. Each registry lists the files of its own onboarding kind.
  apis = merge({
    (local.api.name) = {
      path         = local.api.path
      entrance     = "private"
      caller_kind  = "app"
      display_name = "Azure OpenAI (keyless)"
      description  = "Chat completions and embeddings of the Azure OpenAI 2024-10-21 contract for onboarded apps, from the platform's private network only. Entra token for api://app-aigw-${var.environment}; no keys. Source: aiplz-gateway-config."
    }
    }, var.foundry_agents_enabled ? {
    "${local.api.name}-foundry" = {
      path         = "foundry/${local.api.path}"
      entrance     = "foundry"
      caller_kind  = "foundry-project"
      display_name = "Azure OpenAI for Foundry prompt agents (keyless)"
      description  = "The same contract and policies for onboarded Foundry projects (kind foundry-project): their prompt agents call it from Microsoft's managed agent inference plane. Entra token for api://app-aigw-${var.environment}; no keys. Source: aiplz-gateway-config, ADR-050."
    }
  } : {})

  # The private API admits these source ranges (and the private endpoint); each becomes a numeric range for the policy.
  private_ranges = [
    for cidr in var.private_source_ranges : {
      from = format("%d", sum([for i, octet in split(".", cidrhost(cidr, 0)) : tonumber(octet) * pow(256, 3 - i)]))
      to   = format("%d", sum([for i, octet in split(".", cidrhost(cidr, -1)) : tonumber(octet) * pow(256, 3 - i)]))
    }
  ]

  # The contract with aiplz-platform/stacks/gateway (brief 5.6): named values the shared fragments reference.
  required_named_values = ["aiplz-env", "aiplz-tenant-id", "aiplz-gateway-app-client-id", "aiplz-gateway-audience"]

  # ------------------------------------------------------------------ onboarding files present (the registry)
  # Only onboarding/<env>/*.yaml counts, sorted, so the registry and the policy are stable across runs.
  onboarding_files = sort(tolist(fileset(var.onboarding_dir, "*.yaml")))
  apps             = [for f in local.onboarding_files : trimsuffix(f, ".yaml")]
  onboarding = {
    for app in local.apps : app => try(yamldecode(file("${var.onboarding_dir}/${app}.yaml")), null)
  }
  # kind app (the default) or foundry-project (ADR-050); an unknown kind is in no registry and fails the contract.
  kinds = { for app, doc in local.onboarding : app => try(tostring(doc.kind), "app") }

  # Cross-file checks only this root can make (each onboarding root sees one file). Values are read
  # defensively so a broken file reports through the precondition, not as an evaluation error.
  caller_object_ids = flatten([
    for app, doc in local.onboarding : [for c in try(doc.callers, []) : { app = app, object_id = try(tostring(c.object_id), "") }]
  ])
  duplicate_object_ids = sort(distinct([
    for c in local.caller_object_ids : c.object_id if length([for d in local.caller_object_ids : d if d.object_id == c.object_id]) > 1
  ]))
  contract = {
    unreadable      = [for app, doc in local.onboarding : app if !can(keys(doc))]
    app_not_file    = [for app, doc in local.onboarding : app if try(tostring(doc.app), "") != app]
    wrong_env       = [for app, doc in local.onboarding : app if try(tostring(doc.env), "") != var.environment]
    unknown_models  = [for app, doc in local.onboarding : app if length(setsubtract(try([for m in doc.models : tostring(m)], ["<missing>"]), var.model_deployments)) > 0]
    bad_object_ids  = [for c in local.caller_object_ids : c.app if !can(regex("^[0-9a-f]{8}-([0-9a-f]{4}-){3}[0-9a-f]{12}$", c.object_id))]
    duplicate_oids  = local.duplicate_object_ids
    wrong_directory = basename(var.onboarding_dir) == var.environment ? [] : [var.onboarding_dir]
    unknown_kinds   = [for app, kind in local.kinds : app if !contains(["app", "foundry-project"], kind)]
    no_entrance     = var.foundry_agents_enabled ? [] : [for app, kind in local.kinds : app if kind == "foundry-project"]
  }

  # ------------------------------------------------------------------ backends (keyless: APIM's system identity)
  foundry_endpoint = trimsuffix(data.azurerm_cognitive_account.foundry.endpoint, "/")
  backends = {
    "foundry-openai" = {
      description     = "Azure OpenAI deployments of ${local.names.foundry_account}, called with APIM's managed identity over the private endpoint."
      url             = "${local.foundry_endpoint}/openai"
      circuit_breaker = var.openai_circuit_breaker
    }
    # A tripped breaker here would only turn every chat call into 503; failures already fail closed.
    "foundry-content-safety" = {
      description     = "Content Safety API of ${local.names.foundry_account} (llm-content-safety), called with APIM's managed identity."
      url             = local.foundry_endpoint
      circuit_breaker = null
    }
  }

  # ------------------------------------------------------------------ PII/PHI anonymisation (ADR-048)
  # Two detectors, chosen per app (onboarding file data_protection.detector). language, the default: Azure AI Language
  # PII on the Foundry account (kind AIServices: the Language endpoint is the account's own host, reached through the
  # same private endpoint as the models). Not the "phi" domain: it leaves out Person and SSN. deid, where the platform
  # runs it: the Health Data Services de-identification service's real-time Tag operation (REST: Deidentify Text,
  # api-version 2024-11-15, GA). Age and Date carry clinical meaning, so an app opts in to them (extra_categories).
  pii = {
    language_url = "${local.foundry_endpoint}/language/:analyze-text?api-version=2026-05-01"
    deid_url     = var.deid_enabled ? "${trimsuffix(data.azapi_resource.deid[0].output.properties.serviceUrl, "/")}/deid?api-version=2024-11-15" : ""
    # inputText allows 48,000 characters (DeidentificationContent.maxLength): one Tag call per request.
    max_deid_chars = 48000
    # De-identification category => placeholder label. Hospital, Organization and Profession carry clinical meaning
    # like Age and Date: masked only when the app opts in. Unknown is still masked (PII).
    deid_labels = {
      Patient         = "PERSON"
      Doctor          = "PERSON"
      MedicalRecord   = "MRN"
      HealthPlan      = "HEALTHPLAN"
      Phone           = "PHONE"
      Fax             = "PHONE"
      Email           = "EMAIL"
      Street          = "ADDRESS"
      City            = "ADDRESS"
      State           = "ADDRESS"
      Zip             = "ADDRESS"
      LocationOther   = "ADDRESS"
      CountryOrRegion = "ADDRESS"
      SocialSecurity  = "SSN"
      Date            = "DATE"
      Age             = "AGE"
      IPAddress       = "IP"
      Url             = "URL"
      Account         = "ID"
      IDNum           = "ID"
      License         = "ID"
      Vehicle         = "ID"
      Device          = "ID"
      BioID           = "ID"
      Username        = "ID"
      Hospital        = "ORG"
      Organization    = "ORG"
      Profession      = "PROFESSION"
    }
    deid_opt_in_categories = ["Age", "Date", "Hospital", "Organization", "Profession"]
    default_categories     = ["Person", "PhoneNumber", "Email", "Address", "USSocialSecurityNumber", "USMedicareBeneficiaryId", "IPAddress"]
    opt_in_categories      = ["Age", "Date"]
    # Language category => placeholder label. Dates come back as DateTime; an unknown category is still masked (PII).
    labels = {
      Person                  = "PERSON"
      PhoneNumber             = "PHONE"
      Email                   = "EMAIL"
      Address                 = "ADDRESS"
      USSocialSecurityNumber  = "SSN"
      USMedicareBeneficiaryId = "MBI"
      IPAddress               = "IP"
      Age                     = "AGE"
      Date                    = "DATE"
      DateTime                = "DATE"
    }
    # Hospital record number: the number after MRN becomes [[MRN_n]] (group 1).
    mrn_pattern          = "\\bMRN[:#\\s-]*(\\d{6,10})\\b"
    confidence_threshold = 0.8
    # Language accepts 5,120 characters per document and 5 documents per call; one call, 5 documents of 5,000.
    max_document_chars = 5000
    max_documents      = 5
    timeout_seconds    = 10
    # App Insights keeps at most 32,768 characters of a trace message.
    log_max_chars = 30000
    system_note   = "Text in [[double brackets]] stands for private data removed by the gateway. Keep every placeholder exactly as written and never guess its value."
  }

  # ------------------------------------------------------------------ usage events (aiplz-platform ADR-051)
  # One usage event per request to the platform's Event Hubs logger, only where the environment runs the usage
  # pipeline. One snippet, rendered the same way here and in stacks/onboarding (the app fragments' refusal): the
  # aiplz-usage-event fragment wraps it, the PII step carries it inline before its refusals.
  usage_event = var.usage_pipeline_enabled ? trimspace(templatefile("${local.policies_dir}/usage-event.xml.tftpl", {
    logger_id = local.names.usage_pipeline.apim_logger
  })) : ""
  usage_fragments = var.usage_pipeline_enabled ? {
    "aiplz-usage-event" = {
      description = "Usage pipeline: one usage event per request to Event Hubs, counts and metadata only (aiplz-gateway-config/policies, aiplz-platform ADR-051)."
      xml         = templatefile("${local.policies_dir}/fragments/aiplz-usage-event.xml.tftpl", { event = local.usage_event })
    }
  } : {}

  # ------------------------------------------------------------------ shared fragments and the API policy
  shared_fragments = merge(local.usage_fragments, {
    "aiplz-validate-token" = {
      description = "Policy 1: Entra token for app-aigw-<env> (aiplz-gateway-config/policies/fragments)."
      xml         = file("${local.policies_dir}/fragments/aiplz-validate-token.xml")
    }
    "aiplz-content-safety" = {
      description = "Policy 4: Prompt Shields and harm categories on chat calls (aiplz-gateway-config/policies/fragments)."
      xml = templatefile("${local.policies_dir}/fragments/aiplz-content-safety.xml.tftpl", {
        backend_id             = "foundry-content-safety"
        chat_url_template      = local.api.chat_url_template
        output_type            = var.content_safety.output_type
        categories             = var.content_safety.categories
        enforce_on_completions = var.content_safety.check_completions ? "true" : "false"
      })
    }
    "aiplz-pii-anonymize" = {
      description = "PII step: personal and health data masked before the model, masked prompt trace (aiplz-gateway-config/policies/fragments, ADR-048)."
      xml = templatefile("${local.policies_dir}/fragments/aiplz-pii-anonymize.xml.tftpl", {
        chat_url_template       = local.api.chat_url_template
        embeddings_url_template = local.api.embeddings_url_template
        language_url            = local.pii.language_url
        language                = "en"
        default_categories      = join(",", local.pii.default_categories)
        opt_in_categories       = join(", ", [for c in local.pii.opt_in_categories : "\"${c}\""])
        deid_enabled            = var.deid_enabled
        deid_url                = local.pii.deid_url
        deid_opt_in_categories  = join(", ", [for c in local.pii.deid_opt_in_categories : "\"${c}\""])
        max_deid_chars          = local.pii.max_deid_chars
        # One map for both detectors: their category names never disagree on a label.
        labels               = var.deid_enabled ? merge(local.pii.labels, local.pii.deid_labels) : local.pii.labels
        metric_labels        = sort(distinct(concat(values(local.pii.labels), var.deid_enabled ? values(local.pii.deid_labels) : [], ["MRN", "PII"])))
        mrn_pattern          = local.pii.mrn_pattern
        confidence_threshold = tostring(local.pii.confidence_threshold)
        max_document_chars   = local.pii.max_document_chars
        max_documents        = local.pii.max_documents
        max_text_chars       = local.pii.max_document_chars * local.pii.max_documents
        timeout_seconds      = local.pii.timeout_seconds
        log_max_chars        = local.pii.log_max_chars
        system_note          = local.pii.system_note
        usage_event          = local.usage_event
      })
    }
    "aiplz-pii-restore" = {
      description = "Outbound: masked completion trace, then placeholders restored in the answer (aiplz-gateway-config/policies/fragments, ADR-048)."
      xml = templatefile("${local.policies_dir}/fragments/aiplz-pii-restore.xml.tftpl", {
        placeholder_pattern = "[A-Z]+_[0-9]+"
        log_max_chars       = local.pii.log_max_chars
      })
    }
    "aiplz-token-metrics" = {
      description = "Policy 7: token metrics per app, model, env and entrance (aiplz-gateway-config/policies/fragments)."
      xml         = file("${local.policies_dir}/fragments/aiplz-token-metrics.xml")
    }
    "aiplz-strip-headers" = {
      description = "Policy 8: strip backend headers (aiplz-gateway-config/policies/fragments)."
      xml         = file("${local.policies_dir}/fragments/aiplz-strip-headers.xml")
    }
    "aiplz-errors" = {
      description = "Policy 8: uniform error bodies in on-error (aiplz-gateway-config/policies/fragments)."
      xml         = file("${local.policies_dir}/fragments/aiplz-errors.xml")
    }
  })

  # The API's App Insights diagnostic. verbosity information: the trace policy's information traces (the masked
  # prompt and completion, source aiplz-content, ADR-048) reach App Insights; error would drop them. Bodies are never
  # logged (modules/apim-api sets body_bytes = 0).
  diagnostic = {
    sampling_percentage = var.diagnostic_sampling_percentage
    verbosity           = "information"
  }

  # The caller registry (aiplz-callers) is part of the API policy: APIM does not let a fragment include another
  # fragment (AI Citadel), so the policy itself includes one app-<app> fragment per onboarding file (ADR-038). The
  # layout works whether or not APIM accepts nested includes.
  callers_registries = {
    for name, api in local.apis : name => trimspace(templatefile("${local.policies_dir}/callers-registry.xml.tftpl", {
      apps = [for app in local.apps : app if local.kinds[app] == api.caller_kind]
    }))
  }
  # ------------------------------------------------------------------ gateway keys (ADR-053)
  # The API each onboarding kind calls, and the product of every onboarded agent linked to it (aiplz-<app>).
  api_for_kind = { for name, api in local.apis : api.caller_kind => name }
  product_apis = {
    for app in local.apps : app => {
      product = "${module.naming.gateway_access.product_prefix}${app}"
      api     = local.api_for_kind[local.kinds[app]]
    } if contains(keys(local.api_for_kind), local.kinds[app])
  }

  api_policies = {
    for name, api in local.apis : name => templatefile("${local.policies_dir}/api-azure-openai.xml.tftpl", {
      api_name              = name
      api_path              = api.path
      entrance              = api.entrance
      caller_kind           = api.caller_kind
      private_source_ranges = var.private_source_ranges
      private_ranges        = local.private_ranges
      registry              = local.callers_registries[name]
      openai_backend_id     = "foundry-openai"
      usage_enabled         = var.usage_pipeline_enabled
      key_header            = module.naming.gateway_access.key_header
    })
  }
  api_policy_xml = local.api_policies[local.api.name]
}
