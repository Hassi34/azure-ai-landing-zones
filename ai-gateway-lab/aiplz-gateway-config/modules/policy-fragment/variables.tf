variable "api_management_id" {
  description = "Resource ID of the API Management service that holds the fragment."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.ApiManagement/service/[^/]+$", var.api_management_id))
    error_message = "api_management_id must be the ARM ID of an API Management service."
  }
}

variable "name" {
  description = "Fragment ID, the name policies use in <include-fragment fragment-id=\"...\"/>."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9-]{1,80}$", var.name))
    error_message = "name must be 1-80 letters, digits or hyphens."
  }
}

variable "description" {
  description = "Description shown in the portal: who owns the fragment and where its source lives."
  type        = string
  nullable    = false

  validation {
    condition     = length(var.description) > 0 && length(var.description) <= 1000
    error_message = "description must be 1-1000 characters."
  }
}

variable "xml" {
  description = "Fragment XML (raw XML, one <fragment> root element), rendered by the caller."
  type        = string
  nullable    = false

  validation {
    condition     = startswith(trimspace(var.xml), "<fragment>") && endswith(trimspace(var.xml), "</fragment>")
    error_message = "xml must have exactly one <fragment> root element."
  }
}
