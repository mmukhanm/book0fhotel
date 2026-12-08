resource "yandex_vpc_network" "this" {
  name = "${var.name}-net"
}

resource "yandex_vpc_subnet" "public" {
  name           = "${var.name}-public-${var.public_subnet.zone}"
  zone           = var.public_subnet.zone
  network_id     = yandex_vpc_network.this.id
  v4_cidr_blocks = [var.public_subnet.cidr]
}

# Private subnets have no public addresses; outbound traffic goes through the NAT gateway.
resource "yandex_vpc_gateway" "nat" {
  name = "${var.name}-nat"
  shared_egress_gateway {}
}

resource "yandex_vpc_route_table" "private" {
  name       = "${var.name}-private-rt"
  network_id = yandex_vpc_network.this.id

  static_route {
    destination_prefix = "0.0.0.0/0"
    gateway_id         = yandex_vpc_gateway.nat.id
  }
}

resource "yandex_vpc_subnet" "private" {
  for_each       = var.private_subnets
  name           = "${var.name}-private-${each.key}"
  zone           = each.key
  network_id     = yandex_vpc_network.this.id
  v4_cidr_blocks = [each.value]
  route_table_id = yandex_vpc_route_table.private.id
}
