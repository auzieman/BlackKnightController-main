#!/usr/bin/env bash
set -euo pipefail
# Consolidated R730: status/start/stop/wait; start uses physical power-on.
# Never controls the retired R630s or powers off edge infrastructure.
here="$(cd "$(dirname "$0")" && pwd)"
exec python3 "$here/lab-power.py" "${1:-status}"
