#!/bin/sh
set -eu

forbidden=${BKC_SERVER2_FORBIDDEN_IP:-10.20.0.114}
holder=${BKC_SERVER2_FORBIDDEN_HOLDER:-10.20.0.114}

if command -v ip >/dev/null 2>&1; then
  if ip -4 addr show | grep -q " ${forbidden}/"; then
    echo "FAIL: ${forbidden} is assigned locally. 147 must release ens18 before server2 PXE." >&2
    exit 2
  fi
fi

if command -v ssh >/dev/null 2>&1; then
  if ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=accept-new \
    "root@${holder}" 'hostname -f; ip -4 addr show ens18 2>/dev/null | grep -F 10.20.0.114 || true' \
    2>/dev/null | grep -q '10.20.0.114'
  then
    echo "FAIL: ${forbidden} still answers as a Debian hop (147). Release it before PXE." >&2
    exit 3
  fi
fi

echo "clearance_ok forbidden_ip=${forbidden} not_held_here"
