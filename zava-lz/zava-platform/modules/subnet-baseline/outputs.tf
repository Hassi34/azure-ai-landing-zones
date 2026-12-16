output "subnet_id" {
  description = "Resource ID of the subnet."
  value       = module.subnet.resource_id
}

output "subnet_name" {
  description = "Name of the subnet."
  value       = var.name
}

output "address_prefix" {
  description = "Address range of the subnet."
  value       = var.address_prefix
}

output "network_security_group_id" {
  description = "Resource ID of the subnet's network security group."
  value       = module.network_security_group.resource_id
}

output "network_security_group_name" {
  description = "Name of the subnet's network security group."
  value       = local.nsg_name
}

output "network_security_group_resource_group_id" {
  description = "Resource group that holds the network security group."
  value       = local.nsg_parent_id
}

output "route_table_id" {
  description = "Associated route table, or null."
  value       = var.route_table_id
}
