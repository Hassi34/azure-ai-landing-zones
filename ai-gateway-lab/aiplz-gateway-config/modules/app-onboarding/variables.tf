variable "environment" {
  description = "dev or prod: the environment the app is attached to."
  type        = string
  nullable    = false

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "app" {
  description = <<-EOT
    The app, from its onboarding file onboarding/<env>/<app>.yaml (format: onboarding/schema.json).
      name               app name = file name; token-limit counter key and the app dimension of token metrics
      kind               app (default: a container agent in an agent landing zone, calls /openai) | foundry-project
                         (a Foundry project whose prompt agents call /foundry/openai, ADR-050); the landing zone's
                         network is attached by its own file and state, never here (ADR-052)
      owner_group        Entra group that owns the app
      callers            managed identities that may call: readable name and object ID (the token's oid)
      models             deployments the app may call
      tokens_per_minute  llm-token-limit per minute (over it: 429 with Retry-After)
      tokens_per_month   monthly token quota (used up: 403)
      prompt_shields     run content safety (Prompt Shields and harm categories) on the app's chat calls
      data_protection    PII/PHI at the gateway (ADR-048); null attributes take the defaults:
                           data_classification  public | general | confidential | highly_confidential (required)
                           pii_mode             null = the classification's default, or another mode it allows:
                                                  public, general      block (default) | anonymize
                                                  confidential         anonymize (default) | block
                                                  highly_confidential  off (default) | anonymize | block
                                                and detect in dev; in prod for highly_confidential only
                           detector             language (default, Azure AI Language) | deid (Health Data Services
                                                de-identification; the onboarding stack allows it only where the
                                                environment has the service)
                           extra_categories     opt-in categories beyond the defaults: Age, Date; Hospital,
                                                Organization, Profession with the deid detector only
                           log_content          masked prompt and completion in the traces (default true)
      key_generation     raise it to roll the agent's gateway key now (default 1; ADR-053): APIM regenerates the
                         key and this state delivers the new one
  EOT
  type = object({
    name        = string
    kind        = optional(string, "app")
    owner_group = string
    callers = list(object({
      name      = string
      object_id = string
    }))
    models            = list(string)
    tokens_per_minute = number
    tokens_per_month  = number
    prompt_shields    = bool
    data_protection = object({
      data_classification = string
      pii_mode            = optional(string)
      detector            = optional(string, "language")
      extra_categories    = optional(list(string), [])
      log_content         = optional(bool, true)
    })
    key_generation = optional(number, 1)
  })
  nullable = false

  validation {
    condition     = can(regex("^[a-z][a-z0-9]*(-[a-z0-9]+)*$", var.app.name)) && length(var.app.name) >= 2 && length(var.app.name) <= 40
    error_message = "app.name must be 2-40 lowercase letters, digits and single hyphens, starting with a letter."
  }
  validation {
    condition     = contains(["app", "foundry-project"], var.app.kind)
    error_message = "app.kind must be app or foundry-project."
  }
  validation {
    condition     = can(regex("^grp-[a-z0-9]+(-[a-z0-9]+)*$", var.app.owner_group))
    error_message = "app.owner_group must be an Entra group name such as grp-agent-sta-devs."
  }
  validation {
    condition     = length(var.app.callers) >= 1 && length(var.app.callers) <= 10
    error_message = "app.callers must list 1-10 managed identities."
  }
  validation {
    condition     = alltrue([for c in var.app.callers : can(regex("^[0-9a-f]{8}-([0-9a-f]{4}-){3}[0-9a-f]{12}$", c.object_id))])
    error_message = "Every app.callers[].object_id must be a lowercase GUID (the identity's object ID, not its client ID)."
  }
  validation {
    condition     = length(distinct([for c in var.app.callers : c.object_id])) == length(var.app.callers)
    error_message = "app.callers must not list an object ID twice."
  }
  validation {
    condition     = length(var.app.models) >= 1 && length(distinct(var.app.models)) == length(var.app.models) && alltrue([for m in var.app.models : can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$", m))])
    error_message = "app.models must list at least one deployment name, each once."
  }
  validation {
    condition     = var.app.tokens_per_minute >= 1 && floor(var.app.tokens_per_minute) == var.app.tokens_per_minute
    error_message = "app.tokens_per_minute must be a positive integer."
  }
  validation {
    condition     = floor(var.app.tokens_per_month) == var.app.tokens_per_month && var.app.tokens_per_month >= var.app.tokens_per_minute
    error_message = "app.tokens_per_month must be an integer of at least tokens_per_minute."
  }
  validation {
    condition     = contains(keys(local.pii_modes), var.app.data_protection.data_classification)
    error_message = "app.data_protection.data_classification must be public, general, confidential or highly_confidential."
  }
  validation {
    condition     = try(contains(["anonymize", "block", "detect", "off"], var.app.data_protection.pii_mode), true)
    error_message = "app.data_protection.pii_mode must be anonymize, block, detect or off (or null: the classification's default)."
  }
  validation {
    # The classification's modes (local.pii_modes), and detect in dev or for highly_confidential. try(): a null mode
    # (the classification's default) fails contains() and passes; an unknown classification or mode is reported above.
    condition = try(
      !contains(keys(local.pii_modes), var.app.data_protection.data_classification) ||
      !contains(["anonymize", "block", "detect", "off"], var.app.data_protection.pii_mode) ||
      contains(local.pii_modes[var.app.data_protection.data_classification], var.app.data_protection.pii_mode) ||
      (var.app.data_protection.pii_mode == "detect" && (var.environment == "dev" || var.app.data_protection.data_classification == "highly_confidential")),
    true)
    error_message = "app.data_protection.pii_mode ${coalesce(var.app.data_protection.pii_mode, "-")} is not allowed for ${var.app.data_protection.data_classification} data in ${var.environment}: allowed ${join(", ", try(local.pii_modes[var.app.data_protection.data_classification], []))}, the first is the default; detect is allowed in dev for any classification and in prod only for highly_confidential (ADR-048)."
  }
  validation {
    condition     = var.app.key_generation >= 1 && floor(var.app.key_generation) == var.app.key_generation
    error_message = "app.key_generation must be a positive integer (raise it to roll the gateway key)."
  }
  validation {
    condition     = contains(["language", "deid"], var.app.data_protection.detector)
    error_message = "app.data_protection.detector must be language or deid."
  }
  validation {
    condition     = length(setsubtract(var.app.data_protection.extra_categories, ["Age", "Date", "Hospital", "Organization", "Profession"])) == 0 && length(distinct(var.app.data_protection.extra_categories)) == length(var.app.data_protection.extra_categories)
    error_message = "app.data_protection.extra_categories may hold Age, Date, Hospital, Organization and Profession, each once."
  }
  validation {
    # Only the de-identification service reports these categories.
    condition     = var.app.data_protection.detector == "deid" || length(setintersection(var.app.data_protection.extra_categories, ["Hospital", "Organization", "Profession"])) == 0
    error_message = "app.data_protection.extra_categories Hospital, Organization and Profession need detector deid."
  }
}

variable "api_management_id" {
  description = "Resource ID of the API Management service that gets the app-<app> fragment, product and subscription."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.ApiManagement/service/[^/]+$", var.api_management_id))
    error_message = "api_management_id must be the resource ID of an API Management service."
  }
}

variable "gateway_access" {
  description = "Names of the agent's gateway access (aiplz-platform modules/naming gateway_access, ADR-053): product and subscription prefixes, the prefix of the key's secret in the landing zone's Key Vault, and the header the key travels in."
  type = object({
    product_prefix          = string
    subscription_prefix     = string
    gateway_key_name_prefix = string
    key_header              = string
  })
  nullable = false
}

variable "key_vault_id" {
  description = "kind app: resource ID of the landing zone's Key Vault (aiplz-platform modules/agent-landing-zone, ADR-053), which gets the secret <gateway_key_name_prefix><app>; null for a foundry-project."
  type        = string
  default     = null

  validation {
    condition     = !contains(["app", "foundry-project"], var.app.kind) || (var.app.kind == "app") == (var.key_vault_id != null)
    error_message = "key_vault_id is required for kind app (the landing zone's Key Vault holds the agent's gateway key) and must be null for kind foundry-project."
  }
  validation {
    condition     = var.key_vault_id == null || can(regex("^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.KeyVault/vaults/[a-zA-Z0-9-]{3,24}$", var.key_vault_id))
    error_message = "key_vault_id must be the resource ID of a Key Vault."
  }
}

variable "foundry_connection" {
  description = <<-EOT
    kind foundry-project: the project's gateway connection (ADR-050, ADR-053); null for kind app.
      project_id             resource ID of the Foundry project (the onboarding file's only caller)
      name                   connection name (aiplz-platform modules/naming foundry_gateway_connection); the agents name
                             models <name>/<deployment>
      target                 https://<gateway host>/foundry/openai, the Foundry entrance
      audience               the gateway's Entra audience (api://app-aigw-<env>): the project identity's token
      inference_api_version  the Azure OpenAI API version of the entrance
  EOT
  type = object({
    project_id            = string
    name                  = string
    target                = string
    audience              = string
    inference_api_version = string
  })
  default = null

  validation {
    condition     = !contains(["app", "foundry-project"], var.app.kind) || (var.app.kind == "foundry-project") == (var.foundry_connection != null)
    error_message = "foundry_connection is required for kind foundry-project (its project's gateway connection carries the key) and must be null for kind app."
  }
  validation {
    condition = var.foundry_connection == null || (
      can(regex("^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.CognitiveServices/accounts/[^/]+/projects/[^/]+$", var.foundry_connection.project_id)) &&
      can(regex("^https://[^/]+/foundry/openai$", var.foundry_connection.target)) &&
      startswith(var.foundry_connection.audience, "api://") &&
      can(regex("^\\d{4}-\\d{2}-\\d{2}(-preview)?$", var.foundry_connection.inference_api_version))
    )
    error_message = "foundry_connection needs a Foundry project ID, the gateway's https://<host>/foundry/openai target, an api:// audience and a dated API version."
  }
}

variable "key_rotation_days" {
  description = "Days between automatic gateway key rotations (ADR-053): APIM regenerates the key and this state delivers it."
  type        = number
  default     = 60
  nullable    = false

  validation {
    condition     = var.key_rotation_days >= 1 && floor(var.key_rotation_days) == var.key_rotation_days
    error_message = "key_rotation_days must be a positive integer."
  }
}

variable "key_validity_days" {
  description = "Days from a key's rotation to the expiry its Key Vault secret carries (exp): longer than key_rotation_days, so a missed rotation shows before the key stops working."
  type        = number
  default     = 90
  nullable    = false

  validation {
    condition     = var.key_validity_days > var.key_rotation_days && floor(var.key_validity_days) == var.key_validity_days
    error_message = "key_validity_days must be an integer longer than key_rotation_days."
  }
}

variable "fragment_template_path" {
  description = "Path to the app fragment template (policies/app-fragment.xml.tftpl in this repository)."
  type        = string
  nullable    = false
}

variable "usage_event_xml" {
  description = "The usage event (policies/usage-event.xml.tftpl, rendered by the stack) the fragment sends before its model_not_allowed refusal, where the environment runs the usage pipeline (aiplz-platform ADR-051); \"\" = off. A fragment cannot include a fragment, so it is inline."
  type        = string
  default     = ""
  nullable    = false

  validation {
    condition     = var.usage_event_xml == "" || (strcontains(var.usage_event_xml, "<log-to-eventhub logger-id=") && !strcontains(var.usage_event_xml, "Request.Body"))
    error_message = "usage_event_xml must be the rendered usage event (log-to-eventhub, never reading the request body) or \"\"."
  }
}
