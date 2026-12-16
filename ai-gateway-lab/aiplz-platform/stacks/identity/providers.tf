# Microsoft Graph only. The platform apply identity needs Application.ReadWrite.OwnedBy (granted by bootstrap):
# it creates app-aigw-<env> and stays its owner. Credentials come from the environment (ADO federation).
provider "azuread" {
  tenant_id = var.tenant_id
}
