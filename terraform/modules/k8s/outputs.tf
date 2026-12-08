output "cluster_id" { value = yandex_kubernetes_cluster.this.id }
output "registry_id" { value = yandex_container_registry.this.id }
output "node_endpoints" {
  value = [
    for i in data.yandex_compute_instance_group.nodes.instances : {
      ip_address = i.network_interface[0].ip_address
      subnet_id  = i.network_interface[0].subnet_id
    }
  ]
}
