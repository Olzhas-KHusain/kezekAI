#!/usr/bin/env bash
# Read-only cluster report for KezekAI. Streamed to the node over SSH and run
# with `bash -s -- <window>`; it never reads Secrets and never changes state.
set -u

window=${1:-1h}
namespace_dev=kezekai-dev
namespace_prod=kezekai-prod

section() { printf '\n== %s ==\n' "$1"; }

prom() {
  local label=$1 query=$2 line
  line=$(kubectl -n observability exec deploy/prometheus -- \
    promtool query instant http://localhost:9090 "$query" 2>/dev/null | tail -n 1) || line=
  printf '%-34s %s\n' "$label" "${line:-unavailable}"
}

section "host"
date -u
printf 'user: %s\n' "$(id -un 2>/dev/null || echo unknown)"
printf 'kernel: %s\n' "$(uname -r)"
printf 'disk: %s\n' "$(df -h / | tail -n 1)"
free -m | sed -n '1,2p'

section "ssh daemon"
if sshd -T 2>/dev/null | grep -iE '^(passwordauthentication|permitrootlogin|pubkeyauthentication)'; then
  :
else
  echo "sshd -T needs root; ask the operator who set up the key"
fi

section "nodes"
kubectl get nodes -o wide || true
kubectl top nodes || true

section "pods"
kubectl -n "$namespace_dev" get pods -o wide || true
kubectl -n "$namespace_prod" get pods -o wide || true
kubectl -n observability get pods -o wide || true

section "usage (dev)"
kubectl -n "$namespace_dev" top pods --containers || true

section "use: api (dev)"
prom api_cpu_cores_5m 'sum(rate(container_cpu_usage_seconds_total{namespace="kezekai-dev",container="api"}[5m]))'
prom api_cpu_peak "max_over_time( (sum(rate(container_cpu_usage_seconds_total{namespace=\"kezekai-dev\",container=\"api\"}[1m])))[$window:1m] )"
prom api_cpu_limit_cfs 'sum(rate(container_cpu_cfs_periods_total{namespace="kezekai-dev",container="api"}[5m]))'
prom api_cpu_throttled 'sum(rate(container_cpu_cfs_throttled_periods_total{namespace="kezekai-dev",container="api"}[5m]))'
prom api_throttle_ratio 'sum(rate(container_cpu_cfs_throttled_periods_total{namespace="kezekai-dev",container="api"}[5m])) / clamp_min(sum(rate(container_cpu_cfs_periods_total{namespace="kezekai-dev",container="api"}[5m])), 1e-9)'
prom api_throttle_peak "max_over_time( (sum(rate(container_cpu_cfs_throttled_periods_total{namespace=\"kezekai-dev\",container=\"api\"}[1m])) / clamp_min(sum(rate(container_cpu_cfs_periods_total{namespace=\"kezekai-dev\",container=\"api\"}[1m])), 1e-9))[$window:1m] )"
prom api_memory_mib 'sum(container_memory_working_set_bytes{namespace="kezekai-dev",container="api"}) / 1024 / 1024'
prom api_memory_peak_mib "max_over_time( (sum(container_memory_working_set_bytes{namespace=\"kezekai-dev\",container=\"api\"}) / 1024 / 1024)[$window:1m] )"
prom api_restarts 'sum(kube_pod_container_status_restarts_total{namespace="kezekai-dev",container="api"})'

section "use: postgres (dev)"
prom pg_cpu_cores_5m 'sum(rate(container_cpu_usage_seconds_total{namespace="kezekai-dev",container="postgres"}[5m]))'
prom pg_cpu_peak "max_over_time( (sum(rate(container_cpu_usage_seconds_total{namespace=\"kezekai-dev\",container=\"postgres\"}[1m])))[$window:1m] )"
prom pg_throttle_ratio 'sum(rate(container_cpu_cfs_throttled_periods_total{namespace="kezekai-dev",container="postgres"}[5m])) / clamp_min(sum(rate(container_cpu_cfs_periods_total{namespace="kezekai-dev",container="postgres"}[5m])), 1e-9)'
prom pg_throttle_peak "max_over_time( (sum(rate(container_cpu_cfs_throttled_periods_total{namespace=\"kezekai-dev\",container=\"postgres\"}[1m])) / clamp_min(sum(rate(container_cpu_cfs_periods_total{namespace=\"kezekai-dev\",container=\"postgres\"}[1m])), 1e-9))[$window:1m] )"
prom pg_memory_mib 'sum(container_memory_working_set_bytes{namespace="kezekai-dev",container="postgres"}) / 1024 / 1024'
prom pg_memory_peak_mib "max_over_time( (sum(container_memory_working_set_bytes{namespace=\"kezekai-dev\",container=\"postgres\"}) / 1024 / 1024)[$window:1m] )"

section "secrets present (names only)"
kubectl -n "$namespace_prod" get secret integrations -o name 2>/dev/null || echo "integrations: absent (prod)"
kubectl -n "$namespace_dev" get secret integrations -o name 2>/dev/null || echo "integrations: absent (dev)"

section "done"
