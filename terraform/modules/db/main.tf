resource "random_password" "db" {
  length  = 24
  special = false
}

resource "yandex_mdb_postgresql_cluster" "this" {
  name               = "${var.name}-pg"
  environment        = "PRODUCTION"
  network_id         = var.network_id
  security_group_ids = var.security_group_ids

  config {
    version = "17"
    resources {
      resource_preset_id = var.resource_preset
      disk_type_id       = "network-ssd"
      disk_size          = var.disk_size
    }
    backup_window_start {
      hours   = 2
      minutes = 0
    }
    backup_retain_period_days = 7
  }

  dynamic "host" {
    for_each = var.host_zones
    content {
      zone             = host.value
      subnet_id        = var.subnet_ids[host.value]
      assign_public_ip = false
    }
  }
}

resource "yandex_mdb_postgresql_user" "app" {
  cluster_id = yandex_mdb_postgresql_cluster.this.id
  name       = "hotel_app"
  password   = random_password.db.result
}

resource "yandex_mdb_postgresql_database" "app" {
  cluster_id = yandex_mdb_postgresql_cluster.this.id
  name       = "hotel"
  owner      = yandex_mdb_postgresql_user.app.name

  extension {
    name = "btree_gist" # exclusion constraint against double booking
  }
}
