output "url" { value = "https://${module.ingress.public_ip}" }
output "cluster_id" { value = module.k8s.cluster_id }
output "registry_id" { value = module.k8s.registry_id }
output "lockbox_secret_id" { value = yandex_lockbox_secret.app.id }
output "ci_service_account_id" { value = module.iam.ids["ci"] }
output "dashboard_id" { value = module.monitoring.dashboard_id }
