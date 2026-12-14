locals {
  dns_zone = "kezekai.kz."
  dns_names = {
    "kezekai.kz"     = ""
    "api.kezekai.kz" = "api"
    "dev.kezekai.kz" = "dev"
    "obs.kezekai.kz" = "obs"
  }
  dns_records = {
    for fqdn, label in local.dns_names : fqdn => {
      name      = label
      addresses = [hcloud_server.k3s.ipv4_address]
      ttl       = var.dns_ttl
    }
  }
}

resource "dns_a_record_set" "public" {
  for_each = var.dns_update_server == null ? {} : local.dns_records

  zone      = local.dns_zone
  name      = each.value.name
  addresses = each.value.addresses
  ttl       = each.value.ttl
}
