terraform {
  required_version = ">= 1.9"

  required_providers {
    yandex  = { source = "yandex-cloud/yandex", version = "~> 0.261" }
    random  = { source = "hashicorp/random" }
    tls     = { source = "hashicorp/tls" }
    archive = { source = "hashicorp/archive" }
  }

  # Remote state in Object Storage. The bucket name is passed at init time.
  backend "s3" {
    endpoints                   = { s3 = "https://storage.yandexcloud.net" }
    key                         = "prod/terraform.tfstate"
    region                      = "ru-central1"
    skip_region_validation      = true
    skip_credentials_validation = true
    skip_requesting_account_id  = true
    skip_metadata_api_check     = true
    skip_s3_checksum            = true
  }
}

# Authentication: YC_SERVICE_ACCOUNT_KEY_FILE (sa-terraform), never a personal token.
provider "yandex" {
  cloud_id           = var.cloud_id
  folder_id          = var.folder_id
  zone               = "ru-central1-a"
  storage_access_key = var.storage_access_key
  storage_secret_key = var.storage_secret_key
}

module "app" {
  source             = "../../modules/app"
  name               = "hotel-prod"
  folder_id          = var.folder_id
  db_host_zones      = var.db_host_zones
  db_resource_preset = var.db_resource_preset
  master_zones       = var.master_zones
  node_zones         = var.node_zones
  node_core_fraction = var.node_core_fraction
  node_preemptible   = var.node_preemptible
}
