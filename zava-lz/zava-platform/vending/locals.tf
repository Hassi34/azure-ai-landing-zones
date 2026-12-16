# Landing-zone definitions: one YAML file per landing zone (platform ADR-0251). The typed variable of
# modules/landing-zone validates the shape; the checks below cover what spans files.

locals {
  landing_zones_path = coalesce(var.landing_zones_path, "${path.module}/environments/${var.environment}/landing-zones")

  definitions = {
    for f in fileset(local.landing_zones_path, "*.yaml") :
    trimsuffix(f, ".yaml") => yamldecode(file("${local.landing_zones_path}/${f}"))
  }

  allowed_keys = {
    landing_zone = ["name", "workload", "repository", "subscription", "tags", "budget", "resource_providers", "role_assignments", "access", "environments"]
    environment  = ["criticality", "spoke", "role_assignments"]
  }

  # Placeholder IDs (00000000-0000-0000-0000-…) are committed until the owner confirms which subscription
  # plays which role; plans stop on them.
  placeholder_subscriptions = sort([
    for name, d in local.definitions : name if startswith(try(tostring(d.subscription.id), ""), "00000000-0000-0000-0000-")
  ])

  subscription_ids = [for d in values(local.definitions) : try(tostring(d.subscription.id), "")]

  workload_environments = flatten([
    for d in values(local.definitions) : [for env in keys(try(d.environments, {})) : "${try(d.workload, "")}-${env}"]
  ])

  group_names = toset(flatten([
    for d in values(local.definitions) : concat(
      [for r in try(d.role_assignments, []) : r.group],
      flatten([for e in values(try(d.environments, {})) : [for r in try(e.role_assignments, []) : r.group]]),
    )
  ]))

  used_ip_pools = toset(flatten([
    for d in values(local.definitions) : [
      for e in values(try(d.environments, {})) : try(e.spoke.ip_pool, null) if try(e.spoke.ip_pool, null) != null
    ]
  ]))
}

# Cross-file rules. A failed precondition stops the plan before anything is changed.
resource "terraform_data" "definition_checks" {
  input = sort(keys(local.definitions))

  lifecycle {
    precondition {
      condition     = length(local.definitions) > 0
      error_message = "No landing-zone definitions found in ${local.landing_zones_path}."
    }

    precondition {
      condition     = alltrue([for f, d in local.definitions : try(d.name, null) == f])
      error_message = "Each definition's name must equal its file name (<name>.yaml)."
    }

    precondition {
      condition = alltrue(flatten([
        for d in values(local.definitions) : concat(
          [for k in keys(d) : contains(local.allowed_keys.landing_zone, k)],
          flatten([for e in values(try(d.environments, {})) : [for k in try(keys(e), []) : contains(local.allowed_keys.environment, k)]]),
          [for e in values(try(d.environments, {})) : e != null],
        )
      ]))
      error_message = "Unknown keys in a definition (top level: ${join(", ", local.allowed_keys.landing_zone)}; per environment: ${join(", ", local.allowed_keys.environment)}), or an empty environment (write `dev: {}`)."
    }

    precondition {
      condition     = length(local.placeholder_subscriptions) == 0
      error_message = "Placeholder subscription IDs in: ${join(", ", local.placeholder_subscriptions)}. Fill in the real subscription IDs once the owner has confirmed them."
    }

    precondition {
      condition     = length(distinct(local.subscription_ids)) == length(local.subscription_ids)
      error_message = "Two definitions use the same subscription ID."
    }

    precondition {
      condition     = length(distinct(local.workload_environments)) == length(local.workload_environments)
      error_message = "Two definitions declare the same workload and environment; service connections, environments and variable groups would collide."
    }

    precondition {
      # Each vending environment may only place subscriptions in its own management group tree
      # (platform ADR-0068, ADR-0103).
      condition = alltrue([
        for d in values(local.definitions) : endswith(try(d.subscription.management_group_id, ""), "-canary") == (var.environment == "canary")
      ])
      error_message = "Canary definitions must target -canary management groups, prod definitions must not."
    }

    precondition {
      # access.trace_workspace names another landing zone's workload that has the same environments
      # (platform ADR-0123).
      condition = alltrue(flatten([
        for d in values(local.definitions) : [
          for env in keys(try(d.environments, {})) : contains(keys(local.workload_environment_definitions), "${d.access.trace_workspace}-${env}")
        ] if try(d.access.trace_workspace, null) != null
      ]))
      error_message = "access.trace_workspace must name a workload defined in this vending environment for every environment of the landing zone."
    }
  }
}
