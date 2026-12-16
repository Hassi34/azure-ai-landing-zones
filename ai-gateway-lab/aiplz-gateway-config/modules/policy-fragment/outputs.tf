output "id" {
  description = "Resource ID of the fragment."
  value       = azapi_resource.this.id
}

output "name" {
  description = "Fragment ID (what <include-fragment fragment-id> uses)."
  value       = azapi_resource.this.name
}

output "xml" {
  description = "The XML sent to API Management (before APIM reformats it)."
  value       = var.xml
}

output "content_sha256" {
  description = "SHA-256 of the XML and description; a change triggers the update PUT."
  value       = terraform_data.content_hash.output
}
