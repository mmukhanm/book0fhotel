output "network_id" { value = yandex_vpc_network.this.id }
output "public_subnet_id" { value = yandex_vpc_subnet.public.id }
output "public_subnet_zone" { value = yandex_vpc_subnet.public.zone }
output "private_subnet_ids" { value = { for zone, s in yandex_vpc_subnet.private : zone => s.id } }
output "sg_alb_id" { value = yandex_vpc_security_group.alb.id }
output "sg_k8s_id" { value = yandex_vpc_security_group.k8s.id }
output "sg_k8s_api_id" { value = yandex_vpc_security_group.k8s_api.id }
output "sg_db_id" { value = yandex_vpc_security_group.db.id }
