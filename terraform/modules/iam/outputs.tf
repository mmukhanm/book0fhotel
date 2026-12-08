output "ids" {
  value = { for k, sa in yandex_iam_service_account.this : k => sa.id }
  # Roles must exist before anything starts using the accounts.
  depends_on = [yandex_resourcemanager_folder_iam_member.this]
}
