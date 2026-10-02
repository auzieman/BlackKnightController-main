#!/usr/bin/env bash
set -euo pipefail

action="${BKC_INPUT_ACTION:-${1:-status}}"
case "$action" in
  status|create|destroy) ;;
  *)
    echo "Use status, create, or destroy. Got: $action" >&2
    exit 2
    ;;
esac

here="$(cd "$(dirname "$0")" && pwd)"
key="${LAB_SSH_IDENTITY:-/app/keys/bkc_id_rsa}"
known="${LAB_SSH_KNOWN_HOSTS:-/tmp/bkc-r730-k3d-known_hosts}"
target="${R730_SSH:-root@10.20.0.130}"

echo "=== r730-k3d ${action} run_id=${BKC_RUN_ID:-unset} target=${target} ==="
exec ssh \
  -i "$key" \
  -o IdentitiesOnly=yes \
  -o BatchMode=yes \
  -o ConnectTimeout=10 \
  -o StrictHostKeyChecking=accept-new \
  -o UserKnownHostsFile="$known" \
  "$target" \
  "BKC_RUN_ID=${BKC_RUN_ID:-unset} bash -s -- ${action}" \
  < "$here/r730-k3d.sh"
