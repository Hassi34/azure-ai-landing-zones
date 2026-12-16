# Every name comes from the shared naming module (ADR-020, ADR-032): the same module the stacks and the other two
# repositories call, so the bootstrap and every pipeline agree on names without reading each other's state.

module "naming_shared" {
  source = "../modules/naming"

  subscription_id = var.subscription_id
  suffix          = var.name_suffix
  location        = var.location
}

# Platform and gateway-config names per environment (no workload: workload_code stays null).
module "naming" {
  source   = "../modules/naming"
  for_each = toset(local.environments)

  subscription_id = var.subscription_id
  suffix          = var.name_suffix
  location        = var.location
  environment     = each.key
}

# One agent landing zone per workload and environment (ADR-047, ADR-052): key "<code>-<env>". Its pipeline names
# follow the workload's repository name.
module "naming_workload" {
  source = "../modules/naming"
  for_each = {
    for t in setproduct(keys(var.agent_workloads), local.environments) : "${t[0]}-${t[1]}" => { code = t[0], environment = t[1] }
  }

  subscription_id          = var.subscription_id
  suffix                   = var.name_suffix
  location                 = var.location
  environment              = each.value.environment
  workload_code            = each.value.code
  workload_repository_name = var.agent_workloads[each.value.code].repository_name
}
