# =============================================================================
# apim-backend: one API Management backend that APIM calls with its managed identity.
#
# azurerm_api_management_backend cannot express credentials.managedIdentity, so the backend is an azapi resource
# (AI Citadel modules/llm-routing, stacks/gateway-config). APIM fetches a token for `resource` itself and sends
# it instead of the caller's Authorization header: no key exists anywhere (ADR-008). TLS chain and name are
# always validated. The backend credentials replace the caller's Authorization header (as the AI-Gateway labs
# describe), so the backend never sees the app's token.
# =============================================================================

locals {
  managed_identity = merge(
    { resource = var.managed_identity.resource },
    var.managed_identity.client_id == null ? {} : { clientId = var.managed_identity.client_id },
  )
}

resource "azapi_resource" "this" {
  type      = "Microsoft.ApiManagement/service/backends@2024-06-01-preview"
  name      = var.name
  parent_id = var.api_management_id

  # credentials.managedIdentity is not in azapi's embedded schema for this api-version (AI Citadel does the same).
  schema_validation_enabled = false

  body = {
    properties = {
      description = var.description
      url         = var.url
      protocol    = "http"
      tls = {
        validateCertificateChain = true
        validateCertificateName  = true
      }
      credentials = {
        managedIdentity = local.managed_identity
      }
      circuitBreaker = var.circuit_breaker == null ? null : {
        rules = [{
          name             = "${var.name}-breaker"
          tripDuration     = var.circuit_breaker.trip_duration
          acceptRetryAfter = var.circuit_breaker.accept_retry_after
          failureCondition = {
            count            = var.circuit_breaker.failure_count
            interval         = var.circuit_breaker.failure_interval
            errorReasons     = var.circuit_breaker.error_reasons
            statusCodeRanges = [for r in var.circuit_breaker.status_code_ranges : { min = r.min, max = r.max }]
          }
        }]
      }
    }
  }
}
