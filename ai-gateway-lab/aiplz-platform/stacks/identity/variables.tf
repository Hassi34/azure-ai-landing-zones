variable "additional_owners" {
  description = "Object IDs of further owners of app-aigw-<env> (users or service principals). The applying identity is always an owner."
  type        = set(string)
  default     = []
  nullable    = false
}
