# =============================================================================
# Inputs of the staff assistant workload's landing zone. The workload's agents are in agents.tf (the same in every
# environment); committed per environment in environments/<env>.tfvars (network values); the pipeline passes the rest
# as TF_VAR_*: images, runtime_enabled, gateway_config_principal_id (brief 5.11). images and runtime_enabled have no
# value in the tfvars files on purpose: -var-file would override TF_VAR_*. agent-staff-assistant-down passes no
# runtime_enabled at all and relies on its default, false.
# =============================================================================

# ---------------------------------------------------------------------------------------------- from the pipeline
variable "images" {
  description = "Image of each container agent, by digest: <agent name> = cragentsta<sfx>.azurecr.io/<agent name>@sha256:<64 hex> (the pipeline's step output images, JSON). A missing or empty entry = no app and no job for that agent."
  type        = map(string)
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for name, ref in var.images : ref == "" || can(regex("^[a-z0-9]{5,50}\\.azurecr\\.io/${name}@sha256:[a-f0-9]{64}$", ref))])
    error_message = "Each image must be empty or <registry>.azurecr.io/<agent name>@sha256:<digest> (one repository per agent): deploy by digest, never by tag (ADR-012)."
  }
  validation {
    condition     = length(setsubtract(keys(var.images), [for name, a in var.agents : name if a.kind == "container"])) == 0
    error_message = "images may name only container agents of the agents map."
  }
}

variable "runtime_enabled" {
  description = "Container Apps environment, the agents' apps and test jobs on (true) or off (false: the default, which agent-staff-assistant-down relies on). The VNet, identities and workspace stay."
  type        = bool
  default     = false
  nullable    = false
}

variable "gateway_config_principal_id" {
  description = "Object ID of id-aiplz-gwcfg-apply-<env> (GWCFG_APPLY_PRINCIPAL_ID): Network Contributor on the landing zone's VNet for its attachment to the hub."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.gateway_config_principal_id))
    error_message = "gateway_config_principal_id must be a GUID (an object ID)."
  }
}

# ---------------------------------------------------------------------------------------------- network (tfvars)
variable "address_space" {
  description = "Address space of the landing zone's VNet, shared by the workload's agents: one /22 from the address plan (dev 10.60.4.0/22, prod 10.60.20.0/22)."
  type        = string
  nullable    = false

  validation {
    condition     = can(cidrhost(var.address_space, 0)) && endswith(var.address_space, "/22")
    error_message = "address_space must be a /22."
  }
}

variable "subnet_container_apps_cidr" {
  description = "snet-aca: the Container Apps environment's delegated subnet, a /26 inside address_space."
  type        = string
  nullable    = false

  validation {
    condition     = can(cidrhost(var.subnet_container_apps_cidr, 0))
    error_message = "subnet_container_apps_cidr must be a CIDR."
  }
}

variable "subnet_private_endpoints_cidr" {
  description = "snet-pe: reserved for the workload's own private endpoints, a /27 inside address_space."
  type        = string
  nullable    = false

  validation {
    condition     = can(cidrhost(var.subnet_private_endpoints_cidr, 0))
    error_message = "subnet_private_endpoints_cidr must be a CIDR."
  }
}

variable "gateway_subnet_cidr" {
  description = "CIDR of the hub's snet-pe (dev 10.60.0.64/26, prod 10.60.16.64/26): nsg-aca's only data destination, and where the gateway host must resolve (smoke DNS check)."
  type        = string
  nullable    = false

  validation {
    condition     = can(cidrhost(var.gateway_subnet_cidr, 0)) && cidrhost(var.gateway_subnet_cidr, 0) == split("/", var.gateway_subnet_cidr)[0]
    error_message = "gateway_subnet_cidr must be a CIDR given by its network address (for example 10.60.0.64/26)."
  }
}

variable "log_analytics_retention_days" {
  description = "Retention of the landing zone's Log Analytics workspace (Container Apps logs, ADR-031)."
  type        = number
  default     = 30
  nullable    = false
}

# ---------------------------------------------------------------------------------------------- shared agent settings (tfvars)
variable "chat_deployment" {
  description = "Chat model deployment in the environment's Foundry account, called through the gateway (CHAT_DEPLOYMENT of every container agent and job)."
  type        = string
  default     = "gpt-5-mini"
  nullable    = false
}

variable "embedding_deployment" {
  description = "Embedding model deployment in the environment's Foundry account, called through the gateway (EMBEDDING_DEPLOYMENT of every container agent and job)."
  type        = string
  default     = "text-embedding-3-small"
  nullable    = false
}

variable "openai_api_version" {
  description = "Azure OpenAI API version the gateway exposes (GA 2024-10-21, the spec the azure-openai API is imported from)."
  type        = string
  default     = "2024-10-21"
  nullable    = false

  validation {
    condition     = can(regex("^\\d{4}-\\d{2}-\\d{2}(-preview)?$", var.openai_api_version))
    error_message = "openai_api_version must be a dated version such as 2024-10-21."
  }
}

variable "smoke_timeout_seconds" {
  description = "Replica timeout of each agent's smoke job. The pipeline waits up to 15 minutes for each execution."
  type        = number
  default     = 600
  nullable    = false

  validation {
    condition     = var.smoke_timeout_seconds >= 120 && var.smoke_timeout_seconds <= 840
    error_message = "smoke_timeout_seconds must be 120-840 (below the pipeline's 15-minute wait)."
  }
}

variable "t5_max_requests" {
  description = "Upper bound of requests T5 sends while waiting for the 429 (the staff assistant's limit is 5,000 tokens per minute)."
  type        = number
  default     = 30
  nullable    = false

  validation {
    condition     = var.t5_max_requests >= 1 && var.t5_max_requests <= 200
    error_message = "t5_max_requests must be 1-200."
  }
}

# ---------------------------------------------------------------------------------------------- Foundry agents (tfvars)
variable "foundry_setup" {
  description = "How the landing zone's Foundry projects keep agent state, when the workload has a Foundry agent (agents.tf). basic: Microsoft-managed storage (the lab's default for cost); standard: Cosmos DB, Storage and AI Search in this landing zone, shared by its projects, so conversation state stays in our tenant (production for confidential and highly_confidential agents, ADR-050)."
  type        = string
  default     = "basic"
  nullable    = false
}

variable "foundry_allowed_ip_ranges" {
  description = "Public addresses (CIDR) that may reach the landing zone's Foundry resource endpoint: the portal, the SDK and test T12 from your machine. Everything else is denied. Required for foundry_setup standard (AI Search must restrict its network)."
  type        = list(string)
  default     = []
  nullable    = false
}
