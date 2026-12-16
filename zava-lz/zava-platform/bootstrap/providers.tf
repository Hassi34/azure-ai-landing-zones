provider "azurerm" {
  features {}

  tenant_id       = var.tenant_id
  subscription_id = var.subscription_ids.platform

  # State accounts have shared keys disabled (platform ADR-0012).
  storage_use_azuread = true

  # Core providers only; Dev Center and DevOps Infrastructure are registered explicitly in main.pool.tf.
  resource_provider_registrations = "core"
}

provider "azapi" {
  tenant_id       = var.tenant_id
  subscription_id = var.subscription_ids.platform
}

# The build agents' subscription (platform ADR-0126): sub-canary while sub-platform is a free trial with no Managed
# DevOps Pools quota. Same tenant and sign-in; only the subscription differs.
provider "azurerm" {
  alias = "pool"
  features {}

  tenant_id                       = var.tenant_id
  subscription_id                 = local.pool_subscription_id
  resource_provider_registrations = "core"
}

provider "azapi" {
  alias = "pool"

  tenant_id       = var.tenant_id
  subscription_id = local.pool_subscription_id
}

provider "azuread" {
  tenant_id = var.tenant_id
}

# Authentication: a short-lived PAT exported as AZDO_PERSONAL_ACCESS_TOKEN (platform ADR-0100).
provider "azuredevops" {
  org_service_url = "https://dev.azure.com/${var.azure_devops_organization_name}"
}
