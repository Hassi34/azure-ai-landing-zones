# Interface fixed by the code brief (§5.7) and released by tag: change it only with a new major tag.

variable "workload_code" {
  description = "Short code of the agent workload (for example sta): one landing zone per workload (ADR-052), and every landing-zone name carries it, as in modules/naming."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,5}$", var.workload_code))
    error_message = "workload_code must be 2-6 lowercase letters or digits, starting with a letter."
  }
}

variable "agents" {
  description = <<-EOT
    The workload's agents (ADR-052), keyed by agent name: the name of its onboarding file in aiplz-gateway-config
    (onboarding/<env>/<agent>.yaml), 2-40 lowercase letters, digits and single hyphens. One landing zone hosts them all;
    each agent keeps its own gateway identity, so the gateway's caller registry, model allow-list and limits stay per agent.
      kind    container  an agent the team runs on the landing zone's Container Apps environment. The module creates its
                         user-assigned identity (the gateway caller), AcrPull on the workload's registry and Monitoring
                         Metrics Publisher on the platform App Insights; the team's repository adds its Container App
                         and smoke-test job (names in the output `agents`)
              foundry    a Foundry Agent Service v2 prompt agent (ADR-050): its own Foundry project, whose
                         system-assigned identity is the gateway caller, in the landing zone's one Foundry resource
                         (created with the first Foundry agent; needs `foundry`); its onboarding state adds the
                         connection to the gateway (ADR-053)
      code    2-8 lowercase letters or digits, in every per-agent name (modules/naming agent_codes); probe is reserved
      models  kind foundry only: the deployments its agents name <connection>/<deployment> (the agent's onboarding file's
              models, which the connection lists)
  EOT
  type = map(object({
    kind   = string
    code   = string
    models = optional(list(string), [])
  }))
  nullable = false

  validation {
    condition     = length(var.agents) >= 1
    error_message = "agents must hold at least one agent: a landing zone exists for its workload's agents."
  }
  validation {
    condition     = alltrue([for name in keys(var.agents) : can(regex("^[a-z][a-z0-9]*(-[a-z0-9]+)*$", name)) && length(name) >= 2 && length(name) <= 40])
    error_message = "Each agent name (the key) must be 2-40 lowercase letters, digits and single hyphens, starting with a letter: it is the agent's onboarding file name."
  }
  validation {
    condition     = alltrue([for a in values(var.agents) : contains(["container", "foundry"], a.kind)])
    error_message = "Each agent's kind must be container or foundry."
  }
  validation {
    condition = (
      alltrue([for a in values(var.agents) : can(regex("^[a-z][a-z0-9]{1,7}$", a.code)) && a.code != "probe"]) &&
      length(distinct([for a in values(var.agents) : a.code])) == length(var.agents)
    )
    error_message = "Each agent code must be 2-8 lowercase letters or digits, starting with a letter, not probe (the landing zone's probe identity), and unique in the landing zone."
  }
  # caj-agent-<workload>-<agent>-test-prod, a Container Apps job, is the longest per-agent name: 32 characters at most.
  validation {
    condition     = alltrue([for a in values(var.agents) : length("caj-agent-${var.workload_code}-${a.code}-test-prod") <= 32])
    error_message = "workload_code plus an agent code may hold 11 characters at most (Container Apps names are 32 characters at most)."
  }
  validation {
    condition = alltrue([
      for a in values(var.agents) : a.kind == "foundry" ? (
        length(a.models) >= 1 && length(distinct(a.models)) == length(a.models) && alltrue([for m in a.models : can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$", m))])
      ) : length(a.models) == 0
    ])
    error_message = "A Foundry agent lists its deployments in models (at least one, each once); a container agent lists none (its onboarding file holds them)."
  }
}

variable "environment" {
  description = "Environment: dev or prod."
  type        = string
  nullable    = false

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "location" {
  description = "Azure region (programmatic name). Must be one modules/naming knows an abbreviation for."
  type        = string
  default     = "eastus2"
  nullable    = false

  validation {
    condition     = contains(["eastus2", "eastus", "centralus", "westus3", "swedencentral"], var.location)
    error_message = "location must be eastus2, eastus, centralus, westus3 or swedencentral."
  }
}

variable "subscription_id" {
  description = "Subscription the landing zone is meant for. A plan fails if the azurerm provider is configured for another one."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "subscription_id must be a GUID."
  }
}

variable "resource_group_name" {
  description = "Existing resource group of the landing zone (created by aiplz-platform/bootstrap, so the workload's apply identity can be scoped to it)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[-\\w._()]{1,90}$", var.resource_group_name)) && !endswith(var.resource_group_name, ".")
    error_message = "resource_group_name must be a valid resource group name."
  }
}

variable "address_space" {
  description = "Address space of the landing zone's VNet, shared by the workload's agents: one /22 from the address plan (ADR-019), for example 10.60.4.0/22."
  type        = string
  nullable    = false

  validation {
    condition     = can(cidrhost(var.address_space, 0)) && try(tonumber(split("/", var.address_space)[1]) == 22, false) && cidrhost(var.address_space, 0) == split("/", var.address_space)[0]
    error_message = "address_space must be one /22 given by its network address (for example 10.60.4.0/22)."
  }
}

variable "subnet_container_apps_cidr" {
  description = "snet-aca, delegated to Microsoft.App/environments: a /26 (at least /27, Microsoft's minimum for workload-profile environments) inside address_space."
  type        = string
  nullable    = false

  validation {
    condition = (
      can(cidrhost(var.subnet_container_apps_cidr, 0)) &&
      try(tonumber(split("/", var.subnet_container_apps_cidr)[1]) <= 27 && tonumber(split("/", var.subnet_container_apps_cidr)[1]) >= 22, false) &&
      try(cidrhost("${split("/", var.subnet_container_apps_cidr)[0]}/22", 0) == cidrhost(var.address_space, 0), false)
    )
    error_message = "subnet_container_apps_cidr must be a /22-/27 inside address_space (Container Apps workload profiles need at least a /27)."
  }
}

variable "subnet_private_endpoints_cidr" {
  description = "snet-pe (reserved for the workload's own private endpoints): a /27 inside address_space that does not overlap snet-aca."
  type        = string
  nullable    = false

  validation {
    condition = (
      can(cidrhost(var.subnet_private_endpoints_cidr, 0)) &&
      try(tonumber(split("/", var.subnet_private_endpoints_cidr)[1]) >= 22 && tonumber(split("/", var.subnet_private_endpoints_cidr)[1]) <= 28, false) &&
      try(cidrhost("${split("/", var.subnet_private_endpoints_cidr)[0]}/22", 0) == cidrhost(var.address_space, 0), false)
    )
    error_message = "subnet_private_endpoints_cidr must be a /22-/28 inside address_space."
  }

  # Two aligned prefixes overlap exactly when one contains the other.
  validation {
    condition = try(!(
      (tonumber(split("/", var.subnet_private_endpoints_cidr)[1]) >= tonumber(split("/", var.subnet_container_apps_cidr)[1]) &&
      cidrhost("${split("/", var.subnet_private_endpoints_cidr)[0]}/${split("/", var.subnet_container_apps_cidr)[1]}", 0) == cidrhost(var.subnet_container_apps_cidr, 0)) ||
      (tonumber(split("/", var.subnet_container_apps_cidr)[1]) >= tonumber(split("/", var.subnet_private_endpoints_cidr)[1]) &&
      cidrhost("${split("/", var.subnet_container_apps_cidr)[0]}/${split("/", var.subnet_private_endpoints_cidr)[1]}", 0) == cidrhost(var.subnet_private_endpoints_cidr, 0))
    ), false)
    error_message = "subnet_private_endpoints_cidr must not overlap subnet_container_apps_cidr."
  }
}

variable "gateway_subnet_cidr" {
  description = "CIDR of the hub's snet-pe, where the gateway's private endpoint lives: the only data destination nsg-aca allows (the endpoint's IP changes at every lab-up, the subnet does not)."
  type        = string
  nullable    = false

  validation {
    condition     = can(cidrhost(var.gateway_subnet_cidr, 0)) && cidrhost(var.gateway_subnet_cidr, 0) == split("/", var.gateway_subnet_cidr)[0]
    error_message = "gateway_subnet_cidr must be a CIDR given by its network address (for example 10.60.0.64/26)."
  }
}

variable "registry_id" {
  description = "Resource ID of the workload's container registry (cragent<workload><suffix>); each container agent's identity gets AcrPull on it."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[0-9a-f-]{36}/resourceGroups/[^/]+/providers/Microsoft\\.ContainerRegistry/registries/[a-zA-Z0-9]{5,50}$", var.registry_id))
    error_message = "registry_id must be the resource ID of a container registry."
  }
}

variable "gateway_config_principal_id" {
  description = "Object ID of the gateway-config apply identity (id-aiplz-gwcfg-apply-<env>): Network Contributor on the VNet, so the landing zone's attachment (aiplz-gateway-config onboarding/<env>/landing-zones/<workload>.yaml) can create the peering to the hub and the DNS links. Its rights on the landing zone's Key Vault come from aiplz-platform/bootstrap (ADR-053)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.gateway_config_principal_id))
    error_message = "gateway_config_principal_id must be a GUID (an object ID)."
  }
}

variable "application_insights" {
  description = "The platform's App Insights of the environment (appi-aiplz-<env>-eus2, workspace-based, local authentication off): its resource ID, where each container agent's identity gets Monitoring Metrics Publisher, and its connection string, an identifier rather than a credential, handed to every container through telemetry_env (ADR-049)."
  type = object({
    id                = string
    connection_string = string
  })
  nullable = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[0-9a-f-]{36}/resourceGroups/[^/]+/providers/Microsoft\\.Insights/components/[^/]+$", var.application_insights.id))
    error_message = "application_insights.id must be the resource ID of an App Insights component."
  }
  validation {
    condition     = strcontains(var.application_insights.connection_string, "InstrumentationKey=")
    error_message = "application_insights.connection_string must be an App Insights connection string."
  }
}

variable "runtime_enabled" {
  description = "Container Apps environment on (true) or off (false). lab-down sets false; the VNet, identities and workspace stay."
  type        = bool
  nullable    = false
}

variable "log_analytics_retention_days" {
  description = "Retention of the landing zone's own Log Analytics workspace (Container Apps console and system logs)."
  type        = number
  default     = 30
  nullable    = false

  validation {
    condition     = var.log_analytics_retention_days >= 30 && var.log_analytics_retention_days <= 730 && floor(var.log_analytics_retention_days) == var.log_analytics_retention_days
    error_message = "log_analytics_retention_days must be a whole number from 30 to 730."
  }
}

variable "tags" {
  description = "Tags for every resource (owner, env, data_classification, ...). workload, env and managed_by are added when missing; per-agent resources also get agent = <agent name>."
  type        = map(string)
  default     = {}
  nullable    = false
}

# ---------------------------------------------------------------------------------------------- Foundry (ADR-050)
variable "foundry" {
  description = <<-EOT
    The landing zone's Foundry resource (ADR-050), needed as soon as one agent has kind foundry, null otherwise. One
    Foundry resource per landing zone (kind AIServices, project management on, no model deployments); each Foundry agent
    gets its own project in it, whose prompt agents use the platform's models through the gateway's Foundry entrance;
    the team onboards each project's identity (output agents[<agent>].principal_id) with an onboarding file of kind
    foundry-project, whose state creates the project's connection to the gateway with its key (ADR-053).
      allowed_ip_ranges      public addresses (CIDR) allowed to the Foundry resource's own endpoint (the portal, the SDK,
                             test T12); everything else is denied (networkAcls Deny keeps Azure Policy 037eea7a satisfied)
  EOT
  type = object({
    allowed_ip_ranges = optional(list(string), [])
  })
  default = null

  validation {
    condition     = var.foundry != null || alltrue([for a in values(var.agents) : a.kind != "foundry"])
    error_message = "An agent of kind foundry needs the landing zone's foundry settings (at least foundry = {})."
  }
  validation {
    condition     = var.foundry == null || try(alltrue([for c in var.foundry.allowed_ip_ranges : can(cidrhost(c, 0)) && !startswith(c, "0.0.0.0")]), false)
    error_message = "foundry.allowed_ip_ranges must be CIDR blocks (not 0.0.0.0/x: that would open the Foundry resource to everyone)."
  }
}

variable "foundry_setup" {
  description = <<-EOT
    How Foundry Agent Service keeps the agent state (conversations, files, vector stores) of the landing zone's Foundry
    projects, ADR-050:
      basic     Microsoft-managed storage (60-day retention), nothing else to run: the lab's default for cost
      standard  in this landing zone: one Azure Cosmos DB (serverless), Storage account and AI Search service, shared by
                the landing zone's projects (the service keeps each project's state apart) and declared on each project
                as its capability settings (documentStore, blobStore, vectorStore), so conversation state with PHI stays
                in our tenant. Production requires it for confidential and highly_confidential agents.
    Used only when an agent has kind foundry.
  EOT
  type        = string
  default     = "basic"
  nullable    = false

  validation {
    condition     = contains(["basic", "standard"], var.foundry_setup)
    error_message = "foundry_setup must be basic or standard."
  }
  validation {
    # AI Search with public access must carry IP rules under Azure Policy 037eea7a (ADR-036), and its trusted-service
    # bypass admits the agent service only when public access is on.
    condition     = var.foundry_setup == "basic" || alltrue([for a in values(var.agents) : a.kind != "foundry"]) || try(length(var.foundry.allowed_ip_ranges) >= 1, false)
    error_message = "foundry_setup standard needs at least one foundry.allowed_ip_ranges entry: AI Search must restrict its network (Azure Policy 037eea7a)."
  }
}

variable "name_suffix" {
  description = "Override of the naming suffix of the globally unique Foundry names (modules/naming suffix). Null = derived from subscription_id, as modules/naming does."
  type        = string
  default     = null

  validation {
    condition     = var.name_suffix == null || can(regex("^[a-z0-9]{4,6}$", coalesce(var.name_suffix, "x")))
    error_message = "name_suffix must be 4-6 lowercase letters or digits, or null."
  }
}
