# =============================================================================
# The workload's agents (aiplz-platform ADR-052): this repository is the staff assistant WORKLOAD (code sta, owner
# grp-agent-sta-devs, one data and compliance scope), with one landing zone per environment that hosts all of its
# agents. Adding an agent to the workload is one entry here (plus, for a container agent, its folder agents/<name>/
# and its name in the pipelines' agent list); a different owner or data scope is a different workload (another
# repository, vended by aiplz-platform/bootstrap).
# =============================================================================

variable "agents" {
  description = <<-EOT
    The workload's agents, keyed by agent name: its folder agents/<name>/ (container), its image repository and its
    onboarding file in aiplz-gateway-config (onboarding/<env>/<name>.yaml).
      kind                 container: our code on the landing zone's Container Apps environment (a Container App and its
                           smoke-test job, one image per agent); foundry: a Foundry Agent Service v2 prompt agent (its
                           own Foundry project in the landing zone's Foundry resource, aiplz-platform ADR-050)
      code                 2-8 lowercase letters or digits, in every per-agent name (ca-agent-sta-<code>-<env>, ...)
      data_classification  public | general | confidential | highly_confidential: the agent's onboarding declaration;
                           it must be on this landing zone's side of the PHI boundary (data_boundary)
      models               the deployments the agent calls (its onboarding file's models; a Foundry agent's connection
                           lists them)
      environments         where the agent exists; a container agent runs in every environment (prod gets the digest
                           dev tested), a Foundry agent may be limited to dev (the Foundry entrance is a per-environment
                           switch of the platform)
      max_replicas         container: the upper bound of its HTTP scaling (the minimum is always 0, ADR-045)
      settings             container: its own environment variables (for example TOP_K)
  EOT
  type = map(object({
    kind                = string
    code                = string
    data_classification = optional(string, "confidential")
    models              = list(string)
    environments        = optional(list(string), ["dev", "prod"])
    max_replicas        = optional(number, 2)
    settings            = optional(map(string), {})
  }))
  nullable = false

  default = {
    staff-assistant = {
      kind = "container"
      code = "asst"
      # Staff admin policies are business data where PHI may arrive by accident: the gateway anonymizes by default
      # (aiplz-gateway-config ADR-048).
      data_classification = "confidential"
      models              = ["gpt-5-mini", "text-embedding-3-small"]
      max_replicas        = 2
      settings            = { TOP_K = "3" }
    }
    # A Foundry prompt agent of the same workload (ADR-050), off unless listed; the guide's Foundry steps add it for dev:
    # staff-assistant-foundry = {
    #   kind         = "foundry"
    #   code         = "fdry"
    #   models       = ["gpt-5-mini"]
    #   environments = ["dev"]
    # }
  }

  validation {
    condition     = alltrue([for a in values(var.agents) : contains(["container", "foundry"], a.kind)])
    error_message = "Each agent's kind must be container or foundry."
  }
  validation {
    condition     = alltrue([for a in values(var.agents) : contains(["public", "general", "confidential", "highly_confidential"], a.data_classification)])
    error_message = "Each agent's data_classification must be public, general, confidential or highly_confidential."
  }
  # The PHI boundary (ADR-052): PHI and non-PHI agents never share a landing zone. aiplz-gateway-config refuses the
  # same mix in its onboarding files; refusing it here stops it before anything is built.
  validation {
    condition     = alltrue([for a in values(var.agents) : (a.data_classification == "highly_confidential") == (var.data_boundary == "phi")])
    error_message = "Every agent must be on the landing zone's side of the PHI boundary: highly_confidential agents only with data_boundary phi, every other classification only with non-phi (ADR-052). Put the other agents in another workload."
  }
  validation {
    condition     = alltrue([for a in values(var.agents) : length(a.environments) >= 1 && length(setsubtract(a.environments, ["dev", "prod"])) == 0])
    error_message = "Each agent's environments must list dev and/or prod."
  }
  validation {
    condition     = alltrue([for a in values(var.agents) : a.kind != "container" || toset(a.environments) == toset(["dev", "prod"])])
    error_message = "A container agent runs in every environment: prod deploys the digest dev tested (ADR-012)."
  }
  validation {
    condition     = alltrue([for a in values(var.agents) : length(a.models) >= 1 && alltrue([for m in a.models : can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$", m))])])
    error_message = "Each agent lists at least one model deployment it calls."
  }
  validation {
    condition     = alltrue([for a in values(var.agents) : a.max_replicas >= 1 && a.max_replicas <= 10 && floor(a.max_replicas) == a.max_replicas])
    error_message = "max_replicas must be a whole number from 1 to 10."
  }
  # The shared settings and the telemetry contract belong to the workload and the platform; an agent's own settings
  # may add variables, never replace them, and never carry a key, secret or password (an agent holds no secret: it
  # reads its gateway key from the landing zone's Key Vault at run time, aiplz-platform ADR-053).
  validation {
    condition = alltrue([
      for a in values(var.agents) : alltrue([
        for k in keys(a.settings) : !contains([
          "GATEWAY_URL", "GATEWAY_AUDIENCE", "AZURE_CLIENT_ID", "CHAT_DEPLOYMENT", "EMBEDDING_DEPLOYMENT", "OPENAI_API_VERSION", "GATEWAY_KEY_SECRET_URI",
          "OTEL_SERVICE_NAME", "APPLICATIONINSIGHTS_CONNECTION_STRING", "ENABLE_INSTRUMENTATION", "ENABLE_SENSITIVE_DATA",
          "OTEL_RESOURCE_ATTRIBUTES",
        ], k) && !can(regex("(?i)key|secret|password", k))
      ])
    ])
    error_message = "An agent's settings may not replace the shared settings or the telemetry contract, and never name a key, secret or password."
  }
}

variable "data_boundary" {
  description = "The landing zone's side of the PHI boundary (ADR-052): non-phi (the staff assistant workload: public, general and confidential agents) or phi (highly_confidential agents only). It goes into the landing zone's attachment file in aiplz-gateway-config."
  type        = string
  default     = "non-phi"
  nullable    = false

  validation {
    condition     = contains(["phi", "non-phi"], var.data_boundary)
    error_message = "data_boundary must be phi or non-phi."
  }
}

locals {
  workload_code = "sta"
  owner_group   = "grp-agent-sta-devs"

  # The agents of this environment, by kind.
  agents           = { for name, a in var.agents : name => a if contains(a.environments, var.environment) }
  container_agents = { for name, a in local.agents : name => a if a.kind == "container" }
  foundry_agents   = { for name, a in local.agents : name => a if a.kind == "foundry" }

  # A container agent's app and smoke job exist only while the runtime is on AND an image digest is known for it
  # (§5.9: no tag yet -> its landing zone resources only).
  running = { for name, a in local.container_agents : name => a if var.runtime_enabled && lookup(var.images, name, "") != "" }
}
