#!/usr/bin/env bash
set -euo pipefail

environment=${1:-}
api_image=${2:-}
web_image=${3:-}
manifests=${4:-}
[[ $environment == dev || $environment == prod ]]
[[ $api_image =~ ^ghcr\.io/[a-z0-9-]+/kezekai-api@sha256:[a-f0-9]{64}$ ]]
[[ $web_image =~ ^ghcr\.io/[a-z0-9-]+/kezekai-web@sha256:[a-f0-9]{64}$ ]]

namespace="kezekai-$environment"
kubectl=(kubectl --request-timeout=330s -n "$namespace")
workloads=(api web)
revisions=()
templates=()

for index in "${!workloads[@]}"; do
    workload=${workloads[$index]}
    "${kubectl[@]}" rollout status "deployment/$workload" --timeout=300s
    revisions[$index]=$("${kubectl[@]}" get deployment "$workload" \
        -o "jsonpath={.metadata.annotations.deployment\.kubernetes\.io/revision}")
    [[ ${revisions[$index]} =~ ^[1-9][0-9]*$ ]]
    templates[$index]=$("${kubectl[@]}" get deployment "$workload" -o jsonpath='{.spec.template}')
done

attempted=0
rollback() {
    local original_status=$1 index workload current rollback_failed=0
    trap - EXIT
    if (( original_status == 0 || attempted == 0 )); then
        exit "$original_status"
    fi
    echo "Deployment failed in $namespace. Restoring previous revisions." >&2
    for ((index = 0; index < attempted; index++)); do
        workload=${workloads[$index]}
        if current=$("${kubectl[@]}" get deployment "$workload" -o jsonpath='{.spec.template}') &&
            [[ $current == "${templates[$index]}" ]]; then
            continue
        fi
        "${kubectl[@]}" rollout undo "deployment/$workload" \
            --to-revision="${revisions[$index]}" || rollback_failed=1
    done
    for ((index = 0; index < attempted; index++)); do
        workload=${workloads[$index]}
        "${kubectl[@]}" rollout status "deployment/$workload" --timeout=300s || rollback_failed=1
    done
    if (( rollback_failed )); then
        echo "Rollback failed in $namespace. Operator intervention required." >&2
        exit 2
    fi
    exit "$original_status"
}

trap 'rollback "$?"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

# Take a dump before touching Deployments. API runs Alembic on startup, so a
# failed migration must always have a pre-rollout backup.
backup_dir=${BACKUP_DIR:-/var/backups/kezekai}
umask 077
mkdir -p "$backup_dir"
backup="$backup_dir/${namespace}-$(date -u +%Y%m%dT%H%M%SZ).dump"
echo "Backing up PostgreSQL to $backup"
"${kubectl[@]}" exec deploy/postgres -- pg_dump -Fc -U postgres -d kezekai > "$backup"
test -s "$backup"
"${kubectl[@]}" exec -i deploy/postgres -- pg_restore -l < "$backup" > /dev/null
sha256sum "$backup" | awk '{print $1}' > "$backup.sha256"
echo "Backup ready: $(du -h "$backup" | cut -f1), sha256 $(cat "$backup.sha256")"

# Manifests are the source of truth. Until this step existed only the image was
# patched, so every other manifest change silently never reached the cluster.
if [[ -n ${manifests:-} ]]; then
    test -s "$manifests"
    echo "Applying rendered manifests from $manifests"
    "${kubectl[@]}" apply -f "$manifests"
fi

attempted=1
"${kubectl[@]}" patch deployment api --type=strategic -p \
    '{"spec":{"template":{"spec":{"containers":[{"name":"api","image":"'"$api_image"'","imagePullPolicy":"IfNotPresent"}]}}}}'
attempted=2
"${kubectl[@]}" patch deployment web --type=strategic -p \
    '{"spec":{"template":{"spec":{"securityContext":{"sysctls":[{"name":"net.ipv4.ip_unprivileged_port_start","value":"80"}]},"containers":[{"name":"web","image":"'"$web_image"'","imagePullPolicy":"IfNotPresent"}]}}}}'

for workload in "${workloads[@]}"; do
    "${kubectl[@]}" rollout status "deployment/$workload" --timeout=300s
done
