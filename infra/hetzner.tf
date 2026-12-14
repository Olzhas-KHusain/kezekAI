resource "hcloud_ssh_key" "admin" {
  name       = var.ssh_key_name
  public_key = trimspace(var.ssh_public_key)
}

resource "hcloud_firewall" "edge" {
  name = var.firewall_name

  dynamic "rule" {
    for_each = {
      22  = var.ssh_source_cidrs
      80  = toset(["0.0.0.0/0", "::/0"])
      443 = toset(["0.0.0.0/0", "::/0"])
    }
    content {
      direction  = "in"
      protocol   = "tcp"
      port       = rule.key
      source_ips = sort(tolist(rule.value))
    }
  }
}

resource "hcloud_server" "k3s" {
  name        = var.server_name
  server_type = "cx23"
  location    = "hel1"
  image       = var.server_image
  ssh_keys    = [hcloud_ssh_key.admin.id]
  firewall_ids = [
    hcloud_firewall.edge.id
  ]

  user_data = var.k3s_version == null ? null : <<-CLOUD_INIT
    #cloud-config
    runcmd:
      - [curl, -fsSL, -o, /run/install-k3s.sh, https://get.k3s.io]
      - [env, "INSTALL_K3S_VERSION=${var.k3s_version}", sh, /run/install-k3s.sh]
  CLOUD_INIT

  lifecycle {
    prevent_destroy = true
    # These inputs apply at initial provisioning. Rotate keys on the live node.
    ignore_changes = [ssh_keys, user_data]
  }
}
