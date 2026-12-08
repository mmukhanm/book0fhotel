variable "name" { type = string }
variable "network_id" { type = string }
variable "subnet_ids" { type = map(string) }
variable "security_group_ids" { type = list(string) }
variable "host_zones" {
  description = "One host per zone. Two or more zones give automatic failover."
  type        = list(string)
}
variable "resource_preset" { type = string }
variable "disk_size" {
  type    = number
  default = 10
}
