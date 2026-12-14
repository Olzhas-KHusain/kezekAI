variable "server_name" {
  type        = string
  description = "Existing Hetzner Cloud server name, or the name for a new node."
}

variable "server_image" {
  type        = string
  description = "Ubuntu image name or ID. Use the actual image ID when adopting a server."
  default     = "ubuntu-24.04"
}

variable "ssh_key_name" {
  type        = string
  description = "Name of the SSH public key in Hetzner Cloud."
}

variable "ssh_public_key" {
  type        = string
  description = "Public OpenSSH key installed on first boot."
}

variable "firewall_name" {
  type        = string
  description = "Existing or desired Hetzner Cloud firewall name."
  default     = "kezekai-edge"
}

variable "ssh_source_cidrs" {
  type        = set(string)
  description = "CIDRs allowed to connect to SSH, including the deploy runner egress."
  validation {
    condition     = length(var.ssh_source_cidrs) > 0 && alltrue([for cidr in var.ssh_source_cidrs : can(cidrhost(cidr, 0))])
    error_message = "Provide at least one valid SSH source CIDR."
  }
}

variable "k3s_version" {
  type        = string
  description = "Exact k3s version for cloud-init on a fresh node. Leave null for adoption."
  default     = null
  validation {
    condition     = var.k3s_version == null ? true : can(regex("^v[0-9]+\\.[0-9]+\\.[0-9]+\\+k3s[0-9]+$", var.k3s_version))
    error_message = "Use a release version of the form vX.Y.Z+k3sN."
  }
}

variable "kubeconfig_path" {
  type        = string
  description = "Path to an existing kubeconfig reachable locally or through an SSH tunnel."
  default     = "~/.kube/config"
}

variable "kube_context" {
  type        = string
  description = "Explicit kubeconfig context for the KezekAI k3s cluster."
}

variable "manage_cluster" {
  type        = bool
  description = "Enable cluster resources after the k3s API is reachable."
  default     = false
}

variable "cert_manager_version" {
  type        = string
  description = "Exact cert-manager Helm chart version, matching the installed release for adoption."
  default     = "v1.19.4"
}

variable "deploy_kubernetes_users" {
  type        = map(string)
  description = "Kubernetes certificate identities for the SSH deploy accounts."
  default = {
    dev  = "kezekai-deploy-dev"
    prod = "kezekai-deploy-prod"
  }
}

variable "dns_update_server" {
  type        = string
  description = "Authoritative server with RFC 2136 write access. Null keeps only the portable record inventory."
  default     = null
}

variable "dns_ttl" {
  type        = number
  description = "TTL in seconds for the managed A records."
  default     = 300
}
