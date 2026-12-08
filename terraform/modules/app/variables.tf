variable "name" { type = string }
variable "folder_id" { type = string }
variable "db_host_zones" { type = list(string) }
variable "db_resource_preset" { type = string }
variable "master_zones" { type = list(string) }
variable "node_zones" { type = list(string) }
variable "node_core_fraction" { type = number }
variable "node_preemptible" { type = bool }
variable "node_memory" {
  type    = number
  default = 4
}
variable "node_disk_size" {
  type    = number
  default = 30
}
