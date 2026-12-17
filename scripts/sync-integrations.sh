#!/usr/bin/env bash
# Applies the optional `integrations` or API-only `pricing` Secret on the k3s node.
#
# Runs on the server over SSH. The values arrive as a 0600 KEY=VALUE file and are
# never passed as command-line arguments, so they do not appear in `ps`.
set -euo pipefail

namespace=${1:?usage: sync-integrations.sh <namespace> <env-file> <restart:0|1> <worker:0|1> <telegram-worker:0|1> <email-worker:0|1> [integrations|pricing]}
env_file=${2:?missing env file}
restart=${3:-0}
worker=${4:-0}
telegram_worker=${5:-0}
email_worker=${6:-0}
secret=${7:-integrations}
[[ $secret == integrations || $secret == pricing ]] || exit 1

[[ $namespace =~ ^kezekai-(dev|prod)$ ]] || { echo "Unexpected namespace: $namespace" >&2; exit 1; }
[[ -s $env_file ]] || { echo "Integration env file is empty" >&2; exit 1; }
[[ $restart =~ ^[01]$ && $worker =~ ^[01]$ && $telegram_worker =~ ^[01]$ && $email_worker =~ ^[01]$ ]] || { echo "restart/worker flags must be 0 or 1" >&2; exit 1; }

# Refuse anything that is not a plain KEY=value line.
if grep -qvE '^[A-Z][A-Z0-9_]*=[^[:cntrl:]]+$' "$env_file"; then
  echo "Integration env file has an unexpected line" >&2
  exit 1
fi

kubectl=(kubectl --request-timeout=330s -n "$namespace")
keys=$(cut -d= -f1 "$env_file" | paste -sd, -)

if [[ $secret == pricing ]]; then
  refs=$("${kubectl[@]}" get deployment api -o 'jsonpath={.spec.template.spec.containers[?(@.name=="api")].envFrom[*].secretRef.name}')
  [[ " $refs " == *" pricing "* ]] || { echo "Missing pricing envFrom on API" >&2; exit 1; }
fi
"${kubectl[@]}" create secret generic "$secret" \
  --from-env-file="$env_file" --dry-run=client -o yaml |
  "${kubectl[@]}" apply -f - > /dev/null

echo "Secret $secret applied in $namespace: $keys"

if [[ $restart == 1 ]]; then
  "${kubectl[@]}" rollout restart deployment/api
  "${kubectl[@]}" rollout status deployment/api --timeout=300s
fi

# The worker stays scaled down until the webhook and the Meta template are
# approved by hand; this flag only exists for the final switch.
if [[ $worker == 1 ]]; then
  "${kubectl[@]}" scale deployment/whatsapp-worker --replicas=1
  "${kubectl[@]}" rollout status deployment/whatsapp-worker --timeout=120s
fi

if [[ $telegram_worker == 1 ]]; then
  "${kubectl[@]}" scale deployment/telegram-worker --replicas=1
  "${kubectl[@]}" rollout status deployment/telegram-worker --timeout=120s
fi

if [[ $email_worker == 1 ]]; then
  "${kubectl[@]}" scale deployment/email-worker --replicas=1
  "${kubectl[@]}" rollout restart deployment/email-worker
  "${kubectl[@]}" rollout status deployment/email-worker --timeout=120s
fi
