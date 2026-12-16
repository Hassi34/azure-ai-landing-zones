# Zava naming convention (platform ADR-0020, ADR-0058, ADR-0081).
#
#   <abbreviation>-<workload>[-<environment>]-<region>-<nnn>
#
# Globally unique names (storage accounts, Key Vault, ...) get a short deterministic suffix instead of
# the instance number. Abbreviations follow the Cloud Adoption Framework; where CAF has none, the Zava
#  abbreviation is marked below.

locals {
  region_codes = {
    eastus2   = "eus2"
    centralus = "cus"
  }

  abbreviations = {
    resource_group          = "rg"
    user_assigned_identity  = "id"
    virtual_network         = "vnet"
    subnet                  = "snet"
    network_security_group  = "nsg"
    route_table             = "rt"
    private_endpoint        = "pep"
    log_analytics_workspace = "log"
    dev_center              = "dc"  # Zava abbreviation
    dev_center_project      = "dcp" # Zava abbreviation
    managed_devops_pool     = "mdp" # Zava abbreviation
  }

  region   = local.region_codes[var.location]
  instance = format("%03d", var.instance)

  base = join("-", compact([var.workload, var.environment, local.region, local.instance]))

  suffix = substr(sha256(join("|", [var.unique_seed, var.workload, coalesce(var.environment, "-"), var.location])), 0, 4)

  # lower-case letters and digits only, for resources that don't allow hyphens
  compact = replace(lower(join("", compact([var.workload, var.environment, local.region]))), "/[^a-z0-9]/", "")
}
