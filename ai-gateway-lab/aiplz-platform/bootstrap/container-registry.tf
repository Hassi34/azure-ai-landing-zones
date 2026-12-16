# Each agent workload's registry (brief §5.1, ADR-012, ADR-047, ADR-052): built once, promoted by digest. One per
# workload, in its shared resource group, holding one repository per container agent; its CD pushes with the
# workload's dev apply identity (AcrPush, rbac.tf).

resource "azurerm_container_registry" "agent" {
  #checkov:skip=CKV_AZURE_139:Lab compromise "Container images" (ADR-013): ACR Basic has no private endpoint or network rules; Entra-only, admin user off.
  #checkov:skip=CKV_AZURE_163:Lab compromise "Container images": vulnerability scanning needs Defender for Containers, not enabled on the trial.
  #checkov:skip=CKV_AZURE_164:Lab compromise "Container images": content trust needs ACR Premium.
  #checkov:skip=CKV_AZURE_165:Lab compromise "Container images": geo-replication needs ACR Premium.
  #checkov:skip=CKV_AZURE_166:Lab compromise "Container images": quarantine needs ACR Premium.
  #checkov:skip=CKV_AZURE_167:Lab compromise "Container images": the untagged-manifest retention policy needs ACR Premium.
  #checkov:skip=CKV_AZURE_233:Lab compromise "Container images": zone redundancy needs ACR Premium.
  #checkov:skip=CKV_AZURE_237:Lab compromise "Container images": dedicated data endpoints need ACR Premium.
  for_each = local.workloads

  name                = local.agent_names["${each.key}-dev"].container_registry
  resource_group_name = azurerm_resource_group.this["agent-${each.key}-shared"].name
  location            = var.location

  sku                    = "Basic"
  admin_enabled          = false
  anonymous_pull_enabled = false

  tags = local.agent_tags[each.key]["shared"]
}
