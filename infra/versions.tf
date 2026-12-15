terraform {
  required_version = ">= 1.6, < 2.0"

  required_providers {
    hcloud = {
      source  = "hetznercloud/hcloud"
      version = "~> 1.60"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.38.0"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.17.0"
    }
    dns = {
      source  = "hashicorp/dns"
      version = "~> 3.4.0"
    }
  }
}

# Uses HCLOUD_TOKEN from the environment.
provider "hcloud" {}

provider "kubernetes" {
  config_path    = pathexpand(var.kubeconfig_path)
  config_context = var.kube_context
}

provider "helm" {
  kubernetes {
    config_path    = pathexpand(var.kubeconfig_path)
    config_context = var.kube_context
  }
}

provider "dns" {
  dynamic "update" {
    for_each = var.dns_update_server == null ? [] : [var.dns_update_server]
    content {
      server = update.value
      # Credentials are supplied via DNS_UPDATE_KEYNAME, DNS_UPDATE_KEYALGORITHM
      # and DNS_UPDATE_KEYSECRET.
    }
  }
}
