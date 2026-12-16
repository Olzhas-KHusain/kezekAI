#!/usr/bin/env bash
# Offline only. No cluster, SSH, SMTP or analytics.
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
config() {
  env -i PATH="$PATH" PRICING_SMTP_HOST=localhost PRICING_SMTP_FROM=qa@example.invalid \
    PRICING_SMTP_USER=unused PRICING_SMTP_PASSWORD=unused "$@" python3 pricing-config.py "$work/env"
}
config PRICING_MODE=prepare
[[ $(cut -d= -f1 "$work/env") == $'PRICING_SMTP_HOST\nPRICING_SMTP_FROM\nPRICING_SMTP_USER\nPRICING_SMTP_PASSWORD' ]]

# Exercise the actual remote script with a shell stub, never a real kubectl.
kubectl() {
  case "$4" in
    get) echo "${REFS-integrations pricing}" ;;
    create) echo "$7" ;;
    apply) cat > "$work/target" ;;
    *) return 1 ;;
  esac
}
sync_stub() (
  source ./sync-integrations.sh "$@"
)
if REFS=integrations sync_stub kezekai-dev "$work/env" 0 0 0 0 pricing 2>/dev/null; then exit 1; fi
[[ ! -f $work/target ]]
sync_stub kezekai-dev "$work/env" 0 0 0 0 pricing >/dev/null
[[ $(cat "$work/target") == pricing ]]
echo 'RESEND_FROM=qa@example.invalid' > "$work/shared"
sync_stub kezekai-dev "$work/shared" 0 0 0 0 >/dev/null
[[ $(cat "$work/target") == integrations ]]
mv "$work/env" "$work/prepared"
reject() {
  if config "$@" 2>/dev/null; then exit 1; fi
  [[ ! -f $work/env ]]
}
reject PRICING_MODE=prepare PRICING_START=2030-01-01
reject PRICING_MODE=schedule
reject PRICING_MODE=schedule PRICING_START=2030-02-30
reject PRICING_MODE=prepare PRICING_SMTP_USER=
config PRICING_MODE=schedule PRICING_START=2030-01-01
[[ $(cut -d= -f1 "$work/env" | tail -1) == PRICING_START ]]
