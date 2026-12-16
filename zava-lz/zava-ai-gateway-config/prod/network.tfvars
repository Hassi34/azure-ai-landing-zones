# Subnets the gateway adds to its vended /22 spoke (platform ADR-0082): APIM /24, private endpoints /26,
# Logic App /26; the ASE /24 stays reserved (production profile). The spoke, its address range and its
# route table are found by name (ai-platform ADR-0101).

apim_vnet_mode = "integration" # APIM StandardV2 outbound VNet integration (ai-platform ADR-0004)

subnets_enabled = {
  logic_app = true  # usage pipeline on Workflow Standard (ai-platform ADR-0005)
  agent     = false # no Agent Service in the gateway
  ase       = false # reserved for the production profile (app-hosting)
  cicd      = false # the shared Managed DevOps Pool runs in the DevOps spoke (platform ADR-0066)
}

alz_spoke = {
  use_vended_route_table = true # every subnet, APIM included, uses the vended route table
}
