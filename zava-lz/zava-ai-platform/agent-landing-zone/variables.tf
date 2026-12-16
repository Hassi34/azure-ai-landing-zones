# ---------------------------------------------------------------------------------------------------------
# Identity of the landing zone
# ---------------------------------------------------------------------------------------------------------

variable "workload" {
  type        = string
  description = "Workload short code (platform ADR-0058), e.g. `ska`. Lower-case letters and digits, 2-10 characters, because it is part of globally unique names."
  nullable    = false

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,9}$", var.workload))
    error_message = "workload must be 2-10 lower-case letters/digits and start with a letter."
  }
}

variable "environment" {
  type        = string
  description = "Environment of this landing zone instance: `dev` or `prod`."
  nullable    = false

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "location" {
  type        = string
  description = "Region. Must be the region of the vended spoke VNet (East US 2 primary, Central US for DR — platform ADR-0022)."
  default     = "eastus2"
  nullable    = false

  validation {
    condition     = contains(["eastus2", "centralus"], var.location)
    error_message = "location must be eastus2 or centralus."
  }
}

variable "tags" {
  type = object({
    owner               = string
    cost_center         = string
    data_classification = string
    criticality         = string
    application         = optional(string)
    compliance_scope    = optional(string, "HIPAA")
    managed_by          = optional(string)
    additional_tags     = optional(map(string), {})
  })
  description = <<-EOT
    Healthcare tag set (platform ADR-0021), passed to the shared tags module. `environment` comes from
    var.environment. `application` defaults to the workload code and `managed_by` to
    `zava-<workload>/infra`. `data_classification = "PHI"` also blocks Grounding with Bing (ai-platform ADR-0024).
  EOT
  nullable    = false
}

variable "resource_group" {
  type = object({
    create = optional(bool, false)
    name   = optional(string)
  })
  description = <<-EOT
    Workload resource group `rg-<workload>-<env>-<region>-001` that holds every resource of the landing zone.
    Default: subscription vending created it (the same contract the AI gateway uses) and the template reads it
    by name; `create = true` lets the template create it instead.
  EOT
  default     = {}
  nullable    = false
}

# ---------------------------------------------------------------------------------------------------------
# Network (vended spoke — platform ADR-0055; ai-platform ADR-0021, ADR-0152)
# ---------------------------------------------------------------------------------------------------------

variable "virtual_network_id" {
  type        = string
  description = "Resource ID of the vended /22 spoke VNet (subscription vending). The template only adds subnets."
  nullable    = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft.Network/virtualNetworks/[^/]+$", var.virtual_network_id))
    error_message = "virtual_network_id must be a virtual network resource ID."
  }
}

variable "route_table_id" {
  type        = string
  description = "Resource ID of the vended route table (0.0.0.0/0 → hub firewall), associated with every subnet."
  nullable    = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft.Network/routeTables/[^/]+$", var.route_table_id))
    error_message = "route_table_id must be a route table resource ID."
  }
}

variable "subnet_address_prefixes" {
  type = object({
    agent             = optional(string)
    private_endpoints = optional(string)
    container_apps    = optional(string)
    acr_tasks         = optional(string)
  })
  description = <<-EOT
    Overrides for the subnet ranges. Default layout of the vended /22 `x.y.z.0/22` (platform ADR-0082):
    Agent Service `.0/24` (z), Container Apps `/24` (z+1, reserved while disabled), private endpoints
    `/25` (z+2 .0), ACR Tasks `/27` (z+2 .128); the rest is spare. All four are required when the VNet is not a /22.
  EOT
  default     = {}
  nullable    = false
}

# ---------------------------------------------------------------------------------------------------------
# Platform and AI platform lookups (deterministic names, platform ADR-0080; ai-platform ADR-0151)
# ---------------------------------------------------------------------------------------------------------

variable "ai_trace_workspace" {
  type = object({
    resource_id         = optional(string)
    subscription_id     = optional(string)
    subscription_name   = optional(string)
    resource_group_name = optional(string)
    name                = optional(string)
  })
  description = <<-EOT
    AI trace Log Analytics workspace of the environment in the gateway subscription (ai-platform ADR-0027).
    Looked up by name unless `resource_id` is given. Defaults: subscription `sub-aigw-<env>` (found by display
    name unless `subscription_id` is given), resource group `rg-aigw-<env>-<region>-001`, workspace
    `log-aigw-trace-<env>-<region>-001`.
  EOT
  default     = {}
  nullable    = false
}

variable "azure_monitor_private_link_scope" {
  type = object({
    enabled             = optional(bool, true)
    resource_id         = optional(string)
    subscription_id     = optional(string)
    subscription_name   = optional(string, "sub-platform")
    resource_group_name = optional(string)
    name                = optional(string)
  })
  description = <<-EOT
    Hub Azure Monitor Private Link Scope that Application Insights joins (platform ADR-0046, ADR-0071).
    Looked up by name unless `resource_id` is given. Defaults: subscription `sub-platform` (platform ADR-0120), resource group
    `rg-hub-<region>-001`, scope `ampls-hub-<region>-001`. The apply identity needs rights to add scoped
    resources to it.
  EOT
  default     = {}
  nullable    = false
}

# ---------------------------------------------------------------------------------------------------------
# AI gateway connection for Foundry managed (prompt) agents (ai-platform ADR-0029, ADR-0011, ADR-0154)
# ---------------------------------------------------------------------------------------------------------

variable "ai_gateway" {
  type = object({
    endpoint              = string
    audience              = string
    llm_api_path          = optional(string, "openai")
    connection_name       = optional(string, "ai-gateway")
    key_delivery          = optional(string, "secret_header")
    key_header_name       = optional(string, "api-key")
    deployment_in_path    = optional(bool, true)
    inference_api_version = optional(string, "2024-10-21")
    models = list(object({
      name          = string
      model_name    = string
      model_version = string
      format        = optional(string, "OpenAI")
    }))
  })
  description = <<-EOT
    Foundry project connection to the AI gateway (category ApiManagement). Null = no connection.
    - `endpoint`: APIM gateway URL, e.g. https://apim-aigw-dev-eus2-xxxx.azure-api.net (default azure-api.net hostname, ai-platform ADR-0015).
    - `audience`: identifier URI of the gateway app registration (app-aigw-<env>) — the project identity's token carries the `Model.Invoke` app role.
    - `llm_api_path`: path of the gateway's Azure OpenAI-compatible API.
    - `key_delivery`: how the access contract's subscription key travels next to the token:
      `secret_header` (companion CustomKeys connection, key not readable from the connection) or
      `custom_header` (key in the connection's customHeaders, as the forked gateway's access-contract module does).
    - `models`: static model list from the access contract; agents reference `<connection_name>/<name>`.
  EOT
  default     = null

  validation {
    condition     = var.ai_gateway == null || try(contains(["secret_header", "custom_header"], var.ai_gateway.key_delivery), false)
    error_message = "ai_gateway.key_delivery must be secret_header or custom_header."
  }

  validation {
    condition     = var.ai_gateway == null || try(can(regex("^https://[^/]+$", var.ai_gateway.endpoint)), false)
    error_message = "ai_gateway.endpoint must be the https gateway URL without a path or trailing slash."
  }

  validation {
    condition     = var.ai_gateway == null || try(can(regex("^[a-zA-Z0-9][a-zA-Z0-9_-]{2,17}$", var.ai_gateway.connection_name)), false)
    error_message = "ai_gateway.connection_name must be 3-18 letters, digits, '-' or '_' (the companion connection appends -secret-headers)."
  }

  validation {
    condition     = var.ai_gateway == null || try(length(var.ai_gateway.models) > 0, false)
    error_message = "ai_gateway.models must list at least one model of the access contract."
  }
}

variable "ai_gateway_subscription_key" {
  type        = string
  description = "Subscription key of the landing zone's gateway access contract. Ephemeral: written only through write-only arguments, never stored in plan or state. Required when ai_gateway is set."
  default     = null
  sensitive   = true
  ephemeral   = true

  validation {
    condition     = var.ai_gateway == null || var.ai_gateway_subscription_key != null
    error_message = "ai_gateway_subscription_key is required when ai_gateway is set (ai-platform ADR-0011: key plus token on every contract)."
  }
}

variable "ai_gateway_subscription_key_version" {
  type        = number
  description = "Increase after rotating the subscription key so the connection is rewritten (write-only values are not compared)."
  default     = 1
  nullable    = false
}

# ---------------------------------------------------------------------------------------------------------
# Foundry
# ---------------------------------------------------------------------------------------------------------

variable "foundry_projects" {
  type = map(object({
    display_name = optional(string)
    description  = optional(string)
  }))
  description = "Foundry projects in the landing zone's account; each gets the Agent Service capability host, its role assignments and the gateway connection. Key = short project code."
  default     = { main = {} }
  nullable    = false

  validation {
    condition     = length(var.foundry_projects) > 0 && alltrue([for k in keys(var.foundry_projects) : can(regex("^[a-z][a-z0-9]{1,11}$", k))])
    error_message = "foundry_projects needs at least one project; keys are 2-12 lower-case letters/digits."
  }
}

# ---------------------------------------------------------------------------------------------------------
# Component settings (cheapest SKUs with private networking — ai-platform ADR-0156)
# ---------------------------------------------------------------------------------------------------------

variable "search" {
  type = object({
    sku                 = optional(string, "basic")
    replica_count       = optional(number, 1)
    partition_count     = optional(number, 1)
    semantic_search_sku = optional(string, "free")
  })
  description = "Azure AI Search (Agent Service vector store and Foundry IQ). Basic is the cheapest tier with private endpoints."
  default     = {}
  nullable    = false

  validation {
    condition     = contains(["basic", "standard", "standard2", "standard3"], var.search.sku)
    error_message = "search.sku must be basic or a standard tier (free has no private endpoints)."
  }
}

variable "documents_containers" {
  type        = list(string)
  description = "Blob containers created in the document storage account (knowledge corpora indexed by AI Search)."
  default     = ["documents"]
  nullable    = false
}

variable "app_configuration_sku" {
  type        = string
  description = "App Configuration SKU. `developer` is the cheapest with a private endpoint (one allowed); production profile: `standard`."
  default     = "developer"
  nullable    = false

  validation {
    condition     = contains(["developer", "standard", "premium"], var.app_configuration_sku)
    error_message = "app_configuration_sku must be developer, standard or premium (free has no private endpoint)."
  }
}

variable "key_vault" {
  type = object({
    purge_protection_enabled   = optional(bool, true)
    soft_delete_retention_days = optional(number, 7)
  })
  description = "Key Vault (Standard, RBAC). Purge protection stays on for PHI landing zones."
  default     = {}
  nullable    = false
}

variable "acr_tasks_agent_pool" {
  type = object({
    enabled        = optional(bool, true)
    tier           = optional(string, "S1")
    instance_count = optional(number, 0)
  })
  description = <<-EOT
    ACR Tasks dedicated agent pool in its own /27 (ai-platform ADR-0025). Created with `instance_count`
    (default 0 = no cost); the image build pipeline scales it up and down, so Terraform ignores later
    count changes (ai-platform ADR-0161).
  EOT
  default     = {}
  nullable    = false
}

variable "application_insights" {
  type = object({
    internet_ingestion_enabled = optional(bool, true)
    internet_query_enabled     = optional(bool, true)
    daily_data_cap_in_gb       = optional(number, 1)
  })
  description = "Application Insights bound to the AI trace workspace. Internet ingestion stays on while the AMPLS runs in Open mode (platform ADR-0071) and for traces Foundry emits from its managed plane."
  default     = {}
  nullable    = false
}

# ---------------------------------------------------------------------------------------------------------
# Optional components (platform ADR-0059 toggles; ai-platform ADR-0157)
# ---------------------------------------------------------------------------------------------------------

variable "enable_container_apps" {
  type        = bool
  description = "Container Apps environment (workload profiles, Consumption) in its own /24 with a private endpoint (ai-platform ADR-0019). Also creates the workload managed identity."
  default     = false
  nullable    = false
}

variable "enable_durable_task_scheduler" {
  type        = bool
  description = "Durable Task Scheduler with a private endpoint. Needs enable_container_apps for its workers (ai-platform ADR-0034)."
  default     = false
  nullable    = false

  validation {
    condition     = !var.enable_durable_task_scheduler || var.enable_container_apps
    error_message = "Durable Task Scheduler and Container Apps are an optional pair (ai-platform ADR-0034): set enable_container_apps = true as well."
  }
}

variable "durable_task_scheduler" {
  type = object({
    sku            = optional(string, "Consumption")
    capacity       = optional(number)
    task_hub_names = optional(list(string), ["default"])
  })
  description = "Durable Task Scheduler SKU (Consumption = pay per action; Dedicated needs capacity) and task hubs."
  default     = {}
  nullable    = false

  validation {
    condition     = contains(["Consumption", "Dedicated"], var.durable_task_scheduler.sku) && (var.durable_task_scheduler.sku == "Consumption" || var.durable_task_scheduler.capacity != null)
    error_message = "durable_task_scheduler.sku must be Consumption or Dedicated (Dedicated needs capacity)."
  }
}

variable "enable_postgresql" {
  type        = bool
  description = "PostgreSQL Flexible Server (Entra authentication only, private endpoint)."
  default     = false
  nullable    = false

  validation {
    condition     = !var.enable_postgresql || var.postgresql.entra_administrator != null
    error_message = "enable_postgresql needs postgresql.entra_administrator (password authentication is off)."
  }
}

variable "postgresql" {
  type = object({
    sku_name              = optional(string, "B_Standard_B1ms")
    server_version        = optional(string, "16")
    storage_mb            = optional(number, 32768)
    backup_retention_days = optional(number, 7)
    entra_administrator = optional(object({
      object_id      = string
      principal_name = string
      principal_type = optional(string, "Group")
    }))
  })
  description = "PostgreSQL Flexible Server settings. Burstable B1ms is the cheapest SKU; the Entra administrator is usually the App-<name>-Owners group."
  default     = {}
  nullable    = false
}

variable "enable_grounding_with_bing" {
  type        = bool
  description = "Grounding with Bing resource and account connection. Refused for PHI landing zones (ai-platform ADR-0024); Corp-PHI also denies it by policy."
  default     = false
  nullable    = false

  validation {
    condition     = !var.enable_grounding_with_bing || var.tags.data_classification != "PHI"
    error_message = "Grounding with Bing is not allowed when tags.data_classification is PHI (ai-platform ADR-0024)."
  }
}

# ---------------------------------------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------------------------------------

variable "rbac_propagation_wait" {
  type        = string
  description = "Wait between the Agent Service role assignments and the capability host (role assignments take time to apply)."
  default     = "60s"
  nullable    = false
}

variable "enable_telemetry" {
  type        = bool
  description = "Azure Verified Modules usage telemetry (sent to Microsoft)."
  default     = false
  nullable    = false
}

variable "purge_soft_deleted_on_destroy" {
  type        = bool
  description = "Purge the soft-deleted Foundry account right after destroy, so a rebuild can reuse its name (lab lifecycle, platform ADR-0122). Set false in production to keep the 48-hour recovery window."
  default     = true
  nullable    = false
}
