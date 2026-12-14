locals {
  application_namespaces = toset(["dev", "prod"])
}

resource "kubernetes_namespace_v1" "application" {
  for_each = var.manage_cluster ? local.application_namespaces : toset([])

  metadata {
    name = "kezekai-${each.key}"
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "kubernetes_namespace_v1" "cert_manager" {
  count = var.manage_cluster ? 1 : 0

  metadata {
    name = "cert-manager"
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "helm_release" "cert_manager" {
  count = var.manage_cluster ? 1 : 0

  name       = "cert-manager"
  namespace  = kubernetes_namespace_v1.cert_manager[0].metadata[0].name
  repository = "https://charts.jetstack.io"
  chart      = "cert-manager"
  version    = var.cert_manager_version

  values = [yamlencode({ crds = { enabled = true, keep = true } })]
  atomic = true
  wait   = true

  lifecycle {
    prevent_destroy = true
  }
}

resource "kubernetes_role_v1" "deploy" {
  for_each = kubernetes_namespace_v1.application

  metadata {
    name      = "kezekai-deploy"
    namespace = each.value.metadata[0].name
  }

  rule {
    api_groups     = ["apps"]
    resources      = ["deployments"]
    resource_names = ["api", "web"]
    verbs          = ["get", "list", "watch", "patch"]
  }

  rule {
    api_groups = ["apps"]
    resources  = ["replicasets"]
    verbs      = ["get", "list"]
  }
}

resource "kubernetes_role_binding_v1" "deploy" {
  for_each = kubernetes_role_v1.deploy

  metadata {
    name      = each.value.metadata[0].name
    namespace = each.value.metadata[0].namespace
  }

  role_ref {
    api_group = "rbac.authorization.k8s.io"
    kind      = "Role"
    name      = each.value.metadata[0].name
  }

  subject {
    api_group = "rbac.authorization.k8s.io"
    kind      = "User"
    name      = var.deploy_kubernetes_users[each.key]
  }
}
