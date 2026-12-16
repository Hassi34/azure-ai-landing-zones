# One rule collection group per landing zone, read from ./firewall-rules/*.yaml and changed only by PR
# (platform ADR-0037, ADR-0038, ADR-0213). Exists only while the firewall is on.

locals {
  firewall_rule_files = fileset("${path.module}/${var.firewall_rules_path}", "*.yaml")
  firewall_rule_groups = {
    for f in local.firewall_rule_files : trimsuffix(f, ".yaml") => yamldecode(file("${path.module}/${var.firewall_rules_path}/${f}"))
  }

  # Address aliases usable in the rule files (sources; destinations of network rules).
  address_aliases = {
    "@hub"      = var.hubs.primary.address_space
    "@platform" = var.ip_pools.platform
    "@nonprod"  = var.ip_pools.nonprod
    "@prod"     = var.ip_pools.prod
    "@jumpbox"  = local.layout.primary.jumpbox
    "@devops"   = lookup(var.ip_pools.static_reservations, "devops", var.ip_pools.platform)
  }

  firewall_policy_id = "${local.primary.resource_group_id}/providers/Microsoft.Network/firewallPolicies/${local.primary.firewall_policy_name}"
}

resource "azurerm_firewall_policy_rule_collection_group" "landing_zone" {
  for_each = { for k, v in local.firewall_rule_groups : k => v if var.enable_firewall }

  name               = each.value.name
  firewall_policy_id = local.firewall_policy_id
  priority           = each.value.priority

  dynamic "application_rule_collection" {
    for_each = try(each.value.application_rule_collections, [])

    content {
      name     = application_rule_collection.value.name
      priority = application_rule_collection.value.priority
      action   = application_rule_collection.value.action

      dynamic "rule" {
        for_each = application_rule_collection.value.rules

        content {
          name              = rule.value.name
          description       = try(rule.value.description, null)
          source_addresses  = [for a in rule.value.source_addresses : lookup(local.address_aliases, a, a)]
          destination_fqdns = try(rule.value.destination_fqdns, null)

          dynamic "protocols" {
            for_each = rule.value.protocols

            content {
              type = protocols.value.type
              port = protocols.value.port
            }
          }
        }
      }
    }
  }

  dynamic "network_rule_collection" {
    for_each = try(each.value.network_rule_collections, [])

    content {
      name     = network_rule_collection.value.name
      priority = network_rule_collection.value.priority
      action   = network_rule_collection.value.action

      dynamic "rule" {
        for_each = network_rule_collection.value.rules

        content {
          name                  = rule.value.name
          description           = try(rule.value.description, null)
          source_addresses      = [for a in rule.value.source_addresses : lookup(local.address_aliases, a, a)]
          destination_addresses = [for a in rule.value.destination_addresses : lookup(local.address_aliases, a, a)]
          destination_ports     = rule.value.destination_ports
          protocols             = rule.value.protocols
        }
      }
    }
  }

  depends_on = [module.hub]
}
