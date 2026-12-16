# In pipelines the identity apply/plan managed identity signs in with workload identity federation
# (ARM_USE_OIDC / ARM_CLIENT_ID from the service connection); locally, the Azure CLI session is used.
provider "azuread" {
  tenant_id = var.tenant_id
}
