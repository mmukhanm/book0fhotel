locals {
  pod_cidr     = "10.112.0.0/16"
  service_cidr = "10.96.0.0/16"
}

module "vpc" {
  source       = "../vpc"
  name         = var.name
  pod_cidr     = local.pod_cidr
  service_cidr = local.service_cidr
}

module "iam" {
  source    = "../iam"
  name      = var.name
  folder_id = var.folder_id
}

module "storage" {
  source    = "../storage"
  name      = var.name
  folder_id = var.folder_id
  sa_ids    = module.iam.ids
}

module "db" {
  source             = "../db"
  name               = var.name
  network_id         = module.vpc.network_id
  subnet_ids         = module.vpc.private_subnet_ids
  security_group_ids = [module.vpc.sg_db_id]
  host_zones         = var.db_host_zones
  resource_preset    = var.db_resource_preset
}

module "k8s" {
  source             = "../k8s"
  name               = var.name
  network_id         = module.vpc.network_id
  subnet_ids         = module.vpc.private_subnet_ids
  master_zones       = var.master_zones
  node_zones         = var.node_zones
  node_cores         = 2
  node_memory        = var.node_memory
  node_core_fraction = var.node_core_fraction
  node_preemptible   = var.node_preemptible
  node_disk_size     = var.node_disk_size
  pod_cidr           = local.pod_cidr
  service_cidr       = local.service_cidr
  sg_nodes_id        = module.vpc.sg_k8s_id
  sg_api_id          = module.vpc.sg_k8s_api_id
  cluster_sa_id      = module.iam.ids["k8s-cluster"]
  node_sa_id         = module.iam.ids["k8s-nodes"]
}

module "ingress" {
  source            = "../ingress"
  name              = var.name
  network_id        = module.vpc.network_id
  subnet_id         = module.vpc.public_subnet_id
  zone              = module.vpc.public_subnet_zone
  security_group_id = module.vpc.sg_alb_id
  node_endpoints    = module.k8s.node_endpoints
}

# Secrets live in Lockbox; nothing sensitive is committed to Git.
resource "random_password" "jwt" {
  length  = 48
  special = false
}

resource "random_password" "internal" {
  length  = 32
  special = false
}

resource "random_password" "admin" {
  length  = 20
  special = false
}

resource "yandex_iam_service_account_api_key" "logging" {
  service_account_id = module.iam.ids["logging"]
  scopes             = ["yc.monium.telemetry.write"]
}

resource "yandex_lockbox_secret" "app" {
  name = "${var.name}-app"
}

locals {
  # Everything the deploy script needs, so CI only has to know the secret ID.
  secret_entries = {
    DB_HOST             = module.db.host
    DB_NAME             = module.db.name
    DB_USER             = module.db.user
    DB_PASSWORD         = module.db.password
    JWT_SECRET          = random_password.jwt.result
    INTERNAL_TOKEN      = random_password.internal.result
    ADMIN_EMAIL         = "admin@hotel.kz"
    ADMIN_PASSWORD      = random_password.admin.result
    RAW_BUCKET          = module.storage.raw_bucket
    PROCESSED_BUCKET    = module.storage.processed_bucket
    CORE_API_ACCESS_KEY = module.storage.keys.core_api_access_key
    CORE_API_SECRET_KEY = module.storage.keys.core_api_secret_key
    WORKER_ACCESS_KEY   = module.storage.keys.worker_access_key
    WORKER_SECRET_KEY   = module.storage.keys.worker_secret_key
    LOGGING_API_KEY     = yandex_iam_service_account_api_key.logging.secret_key
    CLUSTER_ID          = module.k8s.cluster_id
    REGISTRY_ID         = module.k8s.registry_id
    FOLDER_ID           = var.folder_id
  }
}

resource "yandex_lockbox_secret_version" "app" {
  secret_id = yandex_lockbox_secret.app.id

  dynamic "entries" {
    for_each = nonsensitive(toset(keys(local.secret_entries)))
    content {
      key        = entries.value
      text_value = local.secret_entries[entries.value]
    }
  }
}

resource "yandex_lockbox_secret_iam_member" "functions" {
  secret_id = yandex_lockbox_secret.app.id
  role      = "lockbox.payloadViewer"
  member    = "serviceAccount:${module.iam.ids["functions"]}"
}

module "serverless" {
  source            = "../serverless"
  name              = var.name
  folder_id         = var.folder_id
  network_id        = module.vpc.network_id
  source_dir        = "${path.module}/../../../services/translate-function"
  raw_bucket        = module.storage.raw_bucket
  processed_bucket  = module.storage.processed_bucket
  db_host           = module.db.host
  db_name           = module.db.name
  db_user           = module.db.user
  secret_id         = yandex_lockbox_secret.app.id
  secret_version_id = yandex_lockbox_secret_version.app.id
  function_sa_id    = module.iam.ids["functions"]
  trigger_sa_id     = module.iam.ids["trigger"]
  depends_on        = [yandex_lockbox_secret_iam_member.functions]
}

module "monitoring" {
  source           = "../monitoring"
  name             = var.name
  folder_id        = var.folder_id
  load_balancer_id = module.ingress.load_balancer_id
  db_cluster_id    = module.db.cluster_id
}
