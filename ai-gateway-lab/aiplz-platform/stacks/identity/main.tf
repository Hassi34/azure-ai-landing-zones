# =============================================================================
# stacks/identity: the gateway's Entra resource app (ADR-034). Its own stack because it must outlive lab-down: the
# client ID is the audience of every app's tokens and is written into the gateway's named values at every lab-up.
# =============================================================================

module "gateway_app" {
  source = "../../modules/gateway-entra-app"

  display_name   = local.names.gateway_entra_app
  identifier_uri = local.names.gateway_audience
  owners         = var.additional_owners
}
