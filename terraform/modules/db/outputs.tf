output "cluster_id" { value = yandex_mdb_postgresql_cluster.this.id }
output "host" {
  description = "Always points at the current master, so failover needs no reconfiguration."
  value       = "c-${yandex_mdb_postgresql_cluster.this.id}.rw.mdb.yandexcloud.net"
  depends_on  = [yandex_mdb_postgresql_database.app]
}
output "name" { value = yandex_mdb_postgresql_database.app.name }
output "user" { value = yandex_mdb_postgresql_user.app.name }
output "password" {
  value     = random_password.db.result
  sensitive = true
}
