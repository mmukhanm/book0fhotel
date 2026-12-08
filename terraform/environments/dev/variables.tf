variable "cloud_id" { type = string }
variable "folder_id" { type = string }
variable "storage_access_key" {
  type      = string
  sensitive = true
}
variable "storage_secret_key" {
  type      = string
  sensitive = true
}

variable "db_resource_preset" {
  type    = string
  default = "b2.medium"
}
variable "db_host_zones" {
  type    = list(string)
  default = ["ru-central1-a"]
}
variable "master_zones" {
  type    = list(string)
  default = ["ru-central1-a"]
}
variable "node_zones" {
  type    = list(string)
  default = ["ru-central1-a"]
}
variable "node_core_fraction" {
  type    = number
  default = 50
}
variable "node_preemptible" {
  type    = bool
  default = true
}
