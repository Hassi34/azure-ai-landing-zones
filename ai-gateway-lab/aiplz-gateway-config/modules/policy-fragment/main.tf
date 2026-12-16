# =============================================================================
# policy-fragment: one API Management policy fragment, sent as raw XML.
#
# APIM stores fragments in its own format: it re-indents the XML and turns rawxml into xml, so what Terraform
# reads back never matches what it sent and every plan would show a change. As in AI Citadel
# (modules/apim-policy-fragments), the resource therefore ignores its body after creation, and content changes
# go out as an idempotent PUT that runs whenever the hash of the XML or description changes. The same azapi path
# also avoids the azurerm fragment poller's intermittent 404 after create. A fragment in use is never deleted to
# be replaced: the PUT updates it in place.
# =============================================================================

locals {
  fragment_type = "Microsoft.ApiManagement/service/policyFragments@2024-05-01"
  body = {
    properties = {
      value       = var.xml
      format      = "rawxml"
      description = var.description
    }
  }
}

resource "azapi_resource" "this" {
  type      = local.fragment_type
  name      = var.name
  parent_id = var.api_management_id
  body      = local.body

  # The fragment's LRO status endpoint can lag behind the create; give it time instead of failing early.
  timeouts {
    create = "45m"
    update = "45m"
    delete = "30m"
  }

  lifecycle {
    ignore_changes = [body]
  }
}

resource "terraform_data" "content_hash" {
  input = sha256(jsonencode([var.xml, var.description]))
}

resource "azapi_resource_action" "update" {
  type        = local.fragment_type
  resource_id = azapi_resource.this.id
  method      = "PUT"
  body        = local.body

  timeouts {
    create = "45m"
  }

  lifecycle {
    replace_triggered_by = [terraform_data.content_hash]
  }
}
