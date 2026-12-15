#!/usr/bin/env bash
# Adds one owner public key to the deploy account's authorized_keys.
# Idempotent: the same key is never written twice. Prints fingerprints only.
set -euo pipefail

key=$(printf '%s' "${1:?usage: grant-key.sh <base64 key>}" | base64 -d 2>/dev/null) || {
  echo "Refusing: key is not valid base64" >&2
  exit 1
}
[[ $key =~ ^ssh-ed25519\ [A-Za-z0-9+/]{40,}={0,2}( [^[:cntrl:]]{1,80})?$ ]] || {
  echo "Refusing: unexpected key format" >&2
  exit 1
}

account=$(id -un)
home=$(getent passwd "$account" | cut -d: -f6)
[[ -n $home && -d $home ]]

install -d -m 700 "$home/.ssh"
touch "$home/.ssh/authorized_keys"
chmod 600 "$home/.ssh/authorized_keys"

if grep -qxF "$key" "$home/.ssh/authorized_keys"; then
  echo "Key already present for $account"
else
  printf '%s\n' "$key" >> "$home/.ssh/authorized_keys"
  echo "Key added for $account"
fi

echo "Authorized keys now:"
ssh-keygen -lf "$home/.ssh/authorized_keys"
