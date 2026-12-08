# Application Load Balancer: only 80/443 from the internet.
resource "yandex_vpc_security_group" "alb" {
  name       = "${var.name}-sg-alb"
  network_id = yandex_vpc_network.this.id

  ingress {
    description    = "HTTP from internet (redirected to HTTPS)"
    protocol       = "TCP"
    port           = 80
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
  ingress {
    description    = "HTTPS from internet"
    protocol       = "TCP"
    port           = 443
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
  ingress {
    description       = "Yandex health checks of the balancer itself (required by ALB)"
    protocol          = "TCP"
    port              = 30080
    predefined_target = "loadbalancer_healthchecks"
  }
  egress {
    protocol       = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

# Kubernetes master and nodes: internal cluster traffic and the balancer only.
resource "yandex_vpc_security_group" "k8s" {
  name       = "${var.name}-sg-k8s"
  network_id = yandex_vpc_network.this.id

  ingress {
    description       = "Health checks"
    protocol          = "TCP"
    from_port         = 0
    to_port           = 65535
    predefined_target = "loadbalancer_healthchecks"
  }
  ingress {
    description       = "Master <-> nodes, node <-> node"
    protocol          = "ANY"
    from_port         = 0
    to_port           = 65535
    predefined_target = "self_security_group"
  }
  ingress {
    description    = "Pod and service networks"
    protocol       = "ANY"
    from_port      = 0
    to_port        = 65535
    v4_cidr_blocks = [var.pod_cidr, var.service_cidr]
  }
  ingress {
    description    = "ICMP from private ranges"
    protocol       = "ICMP"
    v4_cidr_blocks = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]
  }
  dynamic "ingress" {
    for_each = var.node_ports
    content {
      description       = "NodePort ${ingress.value} from ALB only"
      protocol          = "TCP"
      port              = ingress.value
      security_group_id = yandex_vpc_security_group.alb.id
    }
  }
  egress {
    protocol       = "ANY"
    from_port      = 0
    to_port        = 65535
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

# Public Kubernetes API for kubectl and CI. Attached to the master only, never to nodes.
resource "yandex_vpc_security_group" "k8s_api" {
  name       = "${var.name}-sg-k8s-api"
  network_id = yandex_vpc_network.this.id

  ingress {
    protocol       = "TCP"
    port           = 443
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
  ingress {
    protocol       = "TCP"
    port           = 6443
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

# PostgreSQL: Yandex Managed PostgreSQL listens on 6432 (connection pooler), not 5432.
resource "yandex_vpc_security_group" "db" {
  name       = "${var.name}-sg-db"
  network_id = yandex_vpc_network.this.id

  ingress {
    description    = "From Kubernetes subnets"
    protocol       = "TCP"
    port           = 6432
    v4_cidr_blocks = values(var.private_subnets)
  }
  ingress {
    description    = "From Cloud Functions connected to this network"
    protocol       = "TCP"
    port           = 6432
    v4_cidr_blocks = ["198.19.0.0/16"]
  }
}
