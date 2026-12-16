output "id" {
  description = "Resource ID of the backend."
  value       = azapi_resource.this.id
}

output "name" {
  description = "Backend ID (what set-backend-service and llm-content-safety use)."
  value       = azapi_resource.this.name
}
