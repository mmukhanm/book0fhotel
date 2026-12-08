output "public_ip" { value = local.public_ip }
output "load_balancer_id" { value = yandex_alb_load_balancer.this.id }
