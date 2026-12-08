resource "yandex_kubernetes_cluster" "this" {
  name                    = "${var.name}-k8s"
  network_id              = var.network_id
  cluster_ipv4_range      = var.pod_cidr
  service_ipv4_range      = var.service_cidr
  service_account_id      = var.cluster_sa_id
  node_service_account_id = var.node_sa_id
  release_channel         = "REGULAR"

  master {
    version            = var.k8s_version
    public_ip          = true
    security_group_ids = [var.sg_nodes_id, var.sg_api_id]

    dynamic "master_location" {
      for_each = var.master_zones
      content {
        zone      = master_location.value
        subnet_id = var.subnet_ids[master_location.value]
      }
    }
  }
}

resource "yandex_kubernetes_node_group" "this" {
  cluster_id = yandex_kubernetes_cluster.this.id
  name       = "${var.name}-nodes"
  version    = var.k8s_version

  instance_template {
    platform_id = "standard-v3"

    resources {
      cores         = var.node_cores
      memory        = var.node_memory
      core_fraction = var.node_core_fraction
    }
    boot_disk {
      type = "network-hdd"
      size = var.node_disk_size
    }
    network_interface {
      subnet_ids         = [for z in var.node_zones : var.subnet_ids[z]]
      nat                = false # no public addresses on worker nodes
      security_group_ids = [var.sg_nodes_id]
    }
    scheduling_policy {
      preemptible = var.node_preemptible
    }
    container_runtime {
      type = "containerd"
    }
  }

  scale_policy {
    fixed_scale {
      size = length(var.node_zones)
    }
  }

  allocation_policy {
    dynamic "location" {
      for_each = var.node_zones
      content {
        zone = location.value
      }
    }
  }

  # vCPU quota is 2 per zone, so nodes are replaced in place instead of adding a surge node.
  deploy_policy {
    max_expansion   = 0
    max_unavailable = 1
  }
}

resource "yandex_container_registry" "this" {
  name = "${var.name}-registry"
}

data "yandex_compute_instance_group" "nodes" {
  instance_group_id = yandex_kubernetes_node_group.this.instance_group_id
}
