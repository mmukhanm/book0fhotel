variable "name" { type = string }

variable "public_subnet" {
  type    = object({ zone = string, cidr = string })
  default = { zone = "ru-central1-a", cidr = "10.10.0.0/24" }
}

variable "private_subnets" {
  description = "Zone => CIDR. Zone b is excluded: the account has no vCPU quota there."
  type        = map(string)
  default = {
    "ru-central1-a" = "10.10.1.0/24"
    "ru-central1-d" = "10.10.2.0/24"
    "ru-central1-e" = "10.10.3.0/24"
  }
}

variable "pod_cidr" { type = string }
variable "service_cidr" { type = string }
variable "node_ports" {
  type    = list(number)
  default = [30080, 30081]
}
