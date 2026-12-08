variable "name" { type = string }
variable "network_id" { type = string }
variable "subnet_id" { type = string }
variable "zone" { type = string }
variable "security_group_id" { type = string }
variable "node_endpoints" {
  type = list(object({ ip_address = string, subnet_id = string }))
}
