#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
action="${BKC_INPUT_ACTION:-${1:-status}}"

case "$action" in
  start|up|on) action=start ;;
  stop|park|down|soft-off|softoff) action=park ;;
  status) action=status ;;
  *)
    echo "Use status, start, or stop. Got: $action" >&2
    exit 2
    ;;
esac

export LAB_SSH_IDENTITY="${LAB_SSH_IDENTITY:-/app/keys/bkc_id_rsa}"
export LAB_SSH_KNOWN_HOSTS="${LAB_SSH_KNOWN_HOSTS:-/tmp/bkc-lab-power-known_hosts}"
export LAB_SSH_STRICT="${LAB_SSH_STRICT:-accept-new}"

script="$here/lab-power.sh"
if [[ ! -f "$script" ]]; then
  script="/app/ops/lab-power.sh"
fi
if [[ ! -f "$script" ]]; then
  echo "lab-power.sh not found" >&2
  exit 2
fi

echo "=== lab-power ${action} run_id=${BKC_RUN_ID:-unset} ==="
exec bash "$script" "$action"
