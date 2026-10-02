#!/usr/bin/env bash
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "This script must run as root." >&2
  exit 1
fi
here="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=refuse-if-build-host.sh
. "${here}/refuse-if-build-host.sh"

prov_if="${BKC_KUBE_PROV_IF:-ens18}"
forbidden="${BKC_SERVER2_FORBIDDEN_IP:-10.20.0.114}"

ip addr del "${forbidden}/24" dev "${prov_if}" 2>/dev/null || true
if grep -q "${forbidden}" /etc/network/interfaces 2>/dev/null; then
  sed -i.bak-bkc-114 "/${forbidden}/d" /etc/network/interfaces
fi

# Stop DHCP client on the provisioning NIC so it cannot reclaim ESXi's address.
if command -v dhclient >/dev/null 2>&1; then
  dhclient -r "${prov_if}" 2>/dev/null || true
fi
ip link set "${prov_if}" down || true

echo "Released ${forbidden} from ${prov_if}. Server2 PXE may use 10.20.0.241."
