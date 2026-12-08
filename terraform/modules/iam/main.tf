# One service account per subsystem, least privilege.
locals {
  accounts = {
    k8s-cluster = ["k8s.clusters.agent", "vpc.publicAdmin", "load-balancer.admin"]
    k8s-nodes   = ["container-registry.images.puller"]
    functions   = ["ai.translate.user"]
    trigger     = ["functions.functionInvoker"]
    core-api    = []
    worker      = []
    logging     = ["monium.logs.writer"]
    ci          = ["container-registry.images.pusher", "k8s.viewer", "k8s.cluster-api.editor", "lockbox.payloadViewer"]
  }

  bindings = merge([
    for sa, roles in local.accounts : {
      for role in roles : "${sa}:${role}" => { sa = sa, role = role }
    }
  ]...)
}

resource "yandex_iam_service_account" "this" {
  for_each = local.accounts
  name     = "sa-${var.name}-${each.key}"
}

resource "yandex_resourcemanager_folder_iam_member" "this" {
  for_each  = local.bindings
  folder_id = var.folder_id
  role      = each.value.role
  member    = "serviceAccount:${yandex_iam_service_account.this[each.value.sa].id}"
}
