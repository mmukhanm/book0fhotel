# Run once: creates the bucket for remote state. Uses local state itself.
terraform {
  required_providers {
    yandex = { source = "yandex-cloud/yandex", version = "~> 0.261" }
    random = { source = "hashicorp/random" }
  }
}

variable "cloud_id" { type = string }
variable "folder_id" { type = string }

provider "yandex" {
  cloud_id  = var.cloud_id
  folder_id = var.folder_id
}

# sa-terraform is the only resource created by hand (allowed by the assignment).
data "yandex_iam_service_account" "terraform" {
  name = "sa-terraform"
}

resource "yandex_iam_service_account_static_access_key" "terraform" {
  service_account_id = data.yandex_iam_service_account.terraform.id
}

resource "random_string" "suffix" {
  length  = 6
  special = false
  upper   = false
}

resource "yandex_storage_bucket" "state" {
  bucket     = "hotel-tfstate-${random_string.suffix.result}"
  folder_id  = var.folder_id
  access_key = yandex_iam_service_account_static_access_key.terraform.access_key
  secret_key = yandex_iam_service_account_static_access_key.terraform.secret_key

  versioning {
    enabled = true
  }
}

output "state_bucket" { value = yandex_storage_bucket.state.bucket }
output "access_key" {
  value     = yandex_iam_service_account_static_access_key.terraform.access_key
  sensitive = true
}
output "secret_key" {
  value     = yandex_iam_service_account_static_access_key.terraform.secret_key
  sensitive = true
}
