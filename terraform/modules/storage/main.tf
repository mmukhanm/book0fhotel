resource "random_string" "suffix" {
  length  = 6
  special = false
  upper   = false
}

locals {
  raw_bucket       = "${var.name}-raw-uploads-${random_string.suffix.result}"
  processed_bucket = "${var.name}-processed-data-${random_string.suffix.result}"
}

resource "yandex_storage_bucket" "raw" {
  bucket        = local.raw_bucket
  folder_id     = var.folder_id
  force_destroy = true

  anonymous_access_flags {
    read        = false
    list        = false
    config_read = false
  }

  lifecycle_rule {
    id      = "delete-temp-files"
    enabled = true
    filter { prefix = "tmp/" }
    expiration { days = 7 }
  }

  lifecycle_rule {
    id      = "cold-after-30-days"
    enabled = true
    filter { prefix = "" }
    transition {
      days          = 30
      storage_class = "COLD"
    }
  }
}

resource "yandex_storage_bucket" "processed" {
  bucket        = local.processed_bucket
  folder_id     = var.folder_id
  force_destroy = true

  anonymous_access_flags {
    read        = false
    list        = false
    config_read = false
  }

  lifecycle_rule {
    id      = "cold-after-30-days"
    enabled = true
    filter { prefix = "" }
    transition {
      days          = 30
      storage_class = "COLD"
    }
  }
}

# Per-bucket access instead of folder-wide storage roles.
resource "yandex_storage_bucket_iam_binding" "raw_uploader" {
  bucket  = yandex_storage_bucket.raw.bucket
  role    = "storage.uploader"
  members = ["serviceAccount:${var.sa_ids["core-api"]}"]
}

resource "yandex_storage_bucket_iam_binding" "raw_viewer" {
  bucket  = yandex_storage_bucket.raw.bucket
  role    = "storage.viewer"
  members = ["serviceAccount:${var.sa_ids["functions"]}"]
}

resource "yandex_storage_bucket_iam_binding" "processed_uploader" {
  bucket = yandex_storage_bucket.processed.bucket
  role   = "storage.uploader"
  members = [
    "serviceAccount:${var.sa_ids["functions"]}",
    "serviceAccount:${var.sa_ids["worker"]}",
  ]
}

resource "yandex_iam_service_account_static_access_key" "core_api" {
  service_account_id = var.sa_ids["core-api"]
}

resource "yandex_iam_service_account_static_access_key" "worker" {
  service_account_id = var.sa_ids["worker"]
}
