locals {
  charts = [
    { id = "node-cpu", title = "K8s nodes: CPU usage, %", queries = ["\"cpu_usage\"{folderId=\"${var.folder_id}\", service=\"compute\", resource_type=\"vm\"}"] },
    { id = "node-ram", title = "K8s nodes: memory", queries = ["\"memory_usage\"{folderId=\"${var.folder_id}\", service=\"compute\", resource_type=\"vm\"}"] },
    { id = "rps", title = "ALB: requests per second", queries = ["\"load_balancer.requests_count_per_second\"{folderId=\"${var.folder_id}\", service=\"application-load-balancer\", load_balancer=\"${var.load_balancer_id}\"}"] },
    { id = "http-5xx", title = "ALB: HTTP 5xx", queries = ["\"load_balancer.requests_count_per_second\"{folderId=\"${var.folder_id}\", service=\"application-load-balancer\", load_balancer=\"${var.load_balancer_id}\", code=\"5*\"}"] },
    { id = "db-cpu", title = "PostgreSQL: CPU", queries = ["\"cpu.user\"{folderId=\"${var.folder_id}\", service=\"managed-postgresql\", resource_id=\"${var.db_cluster_id}\"}"] },
    { id = "db-conn", title = "PostgreSQL: connections", queries = ["\"postgres-total_connections\"{folderId=\"${var.folder_id}\", service=\"managed-postgresql\", resource_id=\"${var.db_cluster_id}\"}"] },
  ]
}

resource "yandex_monitoring_dashboard" "this" {
  name  = "${var.name}-overview"
  title = "Hotel booking: ${var.name}"

  dynamic "widgets" {
    for_each = local.charts
    content {
      position {
        x = (widgets.key % 2) * 18
        y = floor(widgets.key / 2) * 9
        w = 18
        h = 9
      }
      chart {
        chart_id = widgets.value.id
        title    = widgets.value.title
        queries {
          dynamic "target" {
            for_each = widgets.value.queries
            content {
              query = target.value
            }
          }
        }
      }
    }
  }
}
