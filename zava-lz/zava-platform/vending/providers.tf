# Authentication: in pipelines the ARM_* workload-identity variables (platform ADR-0115) — azapi, azuread
# and azuredevops all read them. Locally: Azure CLI sign-in, plus AZDO_PERSONAL_ACCESS_TOKEN for Azure DevOps.

provider "azapi" {
  tenant_id = var.tenant_id
}

provider "azuread" {
  tenant_id = var.tenant_id
}

provider "azuredevops" {
  org_service_url = "https://dev.azure.com/${var.azure_devops.organization_name}"
}
