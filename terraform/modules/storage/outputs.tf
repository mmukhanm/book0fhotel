output "raw_bucket" { value = yandex_storage_bucket.raw.bucket }
output "processed_bucket" { value = yandex_storage_bucket.processed.bucket }

output "keys" {
  sensitive = true
  value = {
    core_api_access_key = yandex_iam_service_account_static_access_key.core_api.access_key
    core_api_secret_key = yandex_iam_service_account_static_access_key.core_api.secret_key
    worker_access_key   = yandex_iam_service_account_static_access_key.worker.access_key
    worker_secret_key   = yandex_iam_service_account_static_access_key.worker.secret_key
  }
}
