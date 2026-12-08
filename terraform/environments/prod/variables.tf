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
  default = "c3-c2-m4"
}
variable "db_host_zones" {
  type    = list(string)
  default = ["ru-central1-a", "ru-central1-d"]
}
variable "master_zones" {
  type    = list(string)
  default = ["ru-central1-a", "ru-central1-d", "ru-central1-e"]
}
variable "node_zones" {
  type    = list(string)
  default = ["ru-central1-a", "ru-central1-d", "ru-central1-e"]
}
variable "node_core_fraction" {
  type    = number
  default = 100
}
variable "node_preemptible" {
  type    = bool
  default = false
}
