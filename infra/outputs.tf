output "server_ipv4" {
  description = "Public IPv4 of the k3s node."
  value       = hcloud_server.k3s.ipv4_address
}

output "public_dns_records" {
  description = "Desired A record sets, including records managed outside an RFC 2136 zone."
  value       = local.dns_records
}

output "namespaces" {
  description = "Application namespaces under Terraform management."
  value       = { for env, ns in kubernetes_namespace_v1.application : env => ns.metadata[0].name }
}
