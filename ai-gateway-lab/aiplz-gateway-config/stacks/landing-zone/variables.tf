variable "landing_zone_file" {
  description = <<-EOT
    Path to onboarding/<env>/landing-zones/<landing_zone>.yaml (the pipelines pass the absolute path as
    TF_VAR_landing_zone_file). If the file has been deleted, this root plans the removal of everything its state owns
    (offboarding, ADR-037), unless an agent file of the environment still names the landing zone (ADR-052).
  EOT
  type        = string
  nullable    = false

  validation {
    condition     = endswith(var.landing_zone_file, ".yaml") && basename(dirname(var.landing_zone_file)) == "landing-zones"
    error_message = "landing_zone_file must be an onboarding/<env>/landing-zones/<landing_zone>.yaml path."
  }

  # A landing zone whose agents are still onboarded may not be detached: the agents would lose their route and their
  # name resolution to the gateway. The agent files sit one folder up, in onboarding/<env>/ (ADR-052). A variable
  # rule, so it also holds for the orphan stage's destroy plan.
  validation {
    condition = fileexists(var.landing_zone_file) || length([
      for f in fileset(dirname(dirname(var.landing_zone_file)), "*.yaml") : f
      if try(tostring(yamldecode(file("${dirname(dirname(var.landing_zone_file))}/${f}")).landing_zone), "") == trimsuffix(basename(var.landing_zone_file), ".yaml")
    ]) == 0
    error_message = "${var.landing_zone_file} is gone, but agent files of the environment still name landing zone ${trimsuffix(basename(var.landing_zone_file), ".yaml")}: ${join(", ", [for f in fileset(dirname(dirname(var.landing_zone_file)), "*.yaml") : f if try(tostring(yamldecode(file("${dirname(dirname(var.landing_zone_file))}/${f}")).landing_zone), "") == trimsuffix(basename(var.landing_zone_file), ".yaml")])}. Offboard those agents first (or move them to another landing zone); detaching the landing zone is refused (ADR-052)."
  }
}

variable "allowed_app_address_space" {
  description = "The environment's address block (data.py NET: dev 10.60.0.0/20, prod 10.60.16.0/20). nsg-pe admits landing zone traffic from this block only, so a VNet outside it could peer but never reach the gateway."
  type        = string
  nullable    = false

  validation {
    condition     = can(cidrhost(var.allowed_app_address_space, 0)) && cidrhost(var.allowed_app_address_space, 0) == split("/", var.allowed_app_address_space)[0]
    error_message = "allowed_app_address_space must be a CIDR block written with its network address (for example 10.60.0.0/20)."
  }
}
