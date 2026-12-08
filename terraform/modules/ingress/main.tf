resource "yandex_vpc_address" "alb" {
  name = "${var.name}-alb-ip"
  external_ipv4_address {
    zone_id = var.zone
  }
}

locals {
  public_ip = yandex_vpc_address.alb.external_ipv4_address[0].address

  # route prefix => NodePort of the Kubernetes service
  backends = {
    auth = { prefix = "/auth", port = 30081 }
    core = { prefix = "/", port = 30080 }
  }
}

# No public domain is available for the course, so a self-signed certificate is
# imported into Certificate Manager and terminated on the balancer.
resource "tls_private_key" "this" {
  algorithm = "RSA"
  rsa_bits  = 2048
}

resource "tls_self_signed_cert" "this" {
  private_key_pem       = tls_private_key.this.private_key_pem
  validity_period_hours = 24 * 90
  allowed_uses          = ["key_encipherment", "digital_signature", "server_auth"]
  ip_addresses          = [local.public_ip]

  subject {
    common_name = local.public_ip
  }
}

resource "yandex_cm_certificate" "this" {
  name = "${var.name}-tls"
  self_managed {
    certificate = tls_self_signed_cert.this.cert_pem
    private_key = tls_private_key.this.private_key_pem
  }
}

resource "yandex_alb_target_group" "nodes" {
  name = "${var.name}-nodes"

  dynamic "target" {
    for_each = var.node_endpoints
    content {
      ip_address = target.value.ip_address
      subnet_id  = target.value.subnet_id
    }
  }
}

resource "yandex_alb_backend_group" "this" {
  for_each = local.backends
  name     = "${var.name}-bg-${each.key}"

  http_backend {
    name             = each.key
    port             = each.value.port
    target_group_ids = [yandex_alb_target_group.nodes.id]

    healthcheck {
      timeout             = "3s"
      interval            = "5s"
      healthy_threshold   = 2
      unhealthy_threshold = 3
      http_healthcheck {
        path = "/health/ready"
      }
    }
  }
}

resource "yandex_alb_http_router" "this" {
  name = "${var.name}-router"
}

resource "yandex_alb_virtual_host" "this" {
  name           = "default"
  http_router_id = yandex_alb_http_router.this.id

  dynamic "route" {
    for_each = ["auth", "core"] # order matters: the "/" prefix must be last
    content {
      name = route.value
      http_route {
        http_match {
          path {
            prefix = local.backends[route.value].prefix
          }
        }
        http_route_action {
          backend_group_id = yandex_alb_backend_group.this[route.value].id
          timeout          = "15s"
        }
      }
    }
  }
}

resource "yandex_alb_load_balancer" "this" {
  name               = "${var.name}-alb"
  network_id         = var.network_id
  security_group_ids = [var.security_group_id]

  allocation_policy {
    location {
      zone_id   = var.zone
      subnet_id = var.subnet_id
    }
  }

  listener {
    name = "https"
    endpoint {
      address {
        external_ipv4_address {
          address = local.public_ip
        }
      }
      ports = [443]
    }
    tls {
      default_handler {
        certificate_ids = [yandex_cm_certificate.this.id]
        http_handler {
          http_router_id = yandex_alb_http_router.this.id
        }
      }
    }
  }

  listener {
    name = "http-redirect"
    endpoint {
      address {
        external_ipv4_address {
          address = local.public_ip
        }
      }
      ports = [80]
    }
    http {
      redirects {
        http_to_https = true
      }
    }
  }
}
