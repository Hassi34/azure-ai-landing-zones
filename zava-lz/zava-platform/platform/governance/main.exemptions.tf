# Policy exemptions as code (platform ADR-0032, ADR-0075). The consuming layer proposes an entry in
# environments/<env>/governance.tfvars by PR; Security-Ops reviews it.

locals {
  # Exemptions the platform owns itself, in every tree (platform ADR-0124): API Management under ai-platform
  # gets its central logs from Deploy-AIC-Diag-Apim (explicit categories, no GatewayLlmLogs) instead of the
  # allLogs rule of the root's Deploy-Diag-LogsCat.
  platform_exemptions = {
    apim-diag-without-llm-logs = {
      scope                           = local.management_group_resource_ids.ai_platform
      management_group_key            = "root"
      policy_assignment_name          = "Deploy-Diag-LogsCat"
      policy_definition_reference_ids = ["apimanagement-service"]
      category                        = "Mitigated"
      description                     = "APIM logs reach the central workspace through Deploy-AIC-Diag-Apim without GatewayLlmLogs, which stay in the AI trace workspace (ai-platform ADR-0102)."
      owner                           = "Security-Ops"
      expires_on                      = null
    }
  }

  policy_exemptions = merge(local.platform_exemptions, var.policy_exemptions)
}

resource "azapi_resource" "policy_exemption" {
  for_each = local.policy_exemptions

  type      = "Microsoft.Authorization/policyExemptions@2022-07-01-preview"
  name      = each.key
  parent_id = each.value.scope

  body = {
    properties = {
      policyAssignmentId           = "${local.management_group_resource_ids[each.value.management_group_key]}/providers/Microsoft.Authorization/policyAssignments/${each.value.policy_assignment_name}"
      policyDefinitionReferenceIds = each.value.policy_definition_reference_ids
      exemptionCategory            = each.value.category
      expiresOn                    = each.value.expires_on
      displayName                  = each.key
      description                  = each.value.description
      metadata = {
        owner     = each.value.owner
        managedBy = "zava-platform/platform/governance"
      }
    }
  }

  depends_on = [module.alz]
}

# Waivers are time-boxed to 90 days (platform ADR-0075): warn in every plan when one is past due or
# runs longer than that.
check "exemption_expiry" {
  assert {
    condition = alltrue([
      for e in values(var.policy_exemptions) :
      e.expires_on == null || (
        timecmp(e.expires_on, plantimestamp()) > 0 &&
        timecmp(e.expires_on, timeadd(plantimestamp(), "2160h")) <= 0
      )
    ])
    error_message = "A policy exemption has expired or expires more than 90 days from now — renew or remove it by PR (platform ADR-0075)."
  }
}
