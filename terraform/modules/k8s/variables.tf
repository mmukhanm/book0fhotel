variable "name" { type = string }
variable "network_id" { type = string }
variable "subnet_ids" { type = map(string) }
variable "master_zones" {
  description = "One zone = zonal master (cheap), three zones = highly available regional master."
  type        = list(string)
}
variable "node_zones" { type = list(string) }
variable "node_cores" { type = number }
variable "node_memory" { type = number }
variable "node_core_fraction" { type = number }
variable "node_preemptible" { type = bool }
variable "node_disk_size" { type = number }
variable "k8s_version" {
  type    = string
  default = "1.33"
}
variable "pod_cidr" { type = string }
variable "service_cidr" { type = string }
variable "sg_nodes_id" { type = string }
variable "sg_api_id" { type = string }
variable "cluster_sa_id" { type = string }
variable "node_sa_id" { type = string }
