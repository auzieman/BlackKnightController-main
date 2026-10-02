#!/usr/bin/env bash
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "This script must run as root." >&2
  exit 1
fi

lan_if="${BKC_KUBE_LAN_IF:-ens19}"
kube2_ip="${BKC_KUBE2_IP:-192.168.1.59}"
kube3_ip="${BKC_KUBE3_IP:-192.168.1.239}"

ip addr del "${kube2_ip}/24" dev "${lan_if}" 2>/dev/null || true
ip addr del "${kube3_ip}/24" dev "${lan_if}" 2>/dev/null || true
sed -i.bak-bkc-kube-members \
  -e "/${kube2_ip}/d" \
  -e "/${kube3_ip}/d" \
  /etc/network/interfaces /etc/hosts || true

echo "Released kube2/kube3 addresses from this lead host."
