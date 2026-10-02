#!/usr/bin/env bash
set -euo pipefail
iface="${BKC_SERVICE_INTERFACE:-eno2}"
expected_mac="${BKC_SERVICE_MAC:-20:04:0f:e9:70:41}"
address="${BKC_SERVICE_ADDRESS:-192.168.2.241}"
prefix="${BKC_SERVICE_PREFIX:-24}"
gateway="${BKC_SERVICE_GATEWAY:-192.168.2.10}"
test "$(cat "/sys/class/net/$iface/address")" = "$expected_mac"
profile=$(nmcli -g GENERAL.CONNECTION device show "$iface")
test -n "$profile"
backup="/var/tmp/bkc-service-network-${BKC_RUN_ID:-manual}"
install -d -m 0700 "$backup"
nmcli connection show "$profile" > "$backup/profile.before"
# Persist the live profile for CoreOS installer network copying. Preserve eno1.
if [[ "$(nmcli -g ipv4.addresses connection show "$profile")" != "$address/$prefix" ]]; then
nmcli connection modify "$profile" ipv4.method manual ipv4.addresses "$address/$prefix" ipv4.gateway '' ipv4.never-default yes ipv4.ignore-auto-dns yes ipv4.dns '' ipv4.routes '' ipv4.routing-rules ''
nmcli device reapply "$iface"
fi
deadline=$((SECONDS + 30))
until ping -I "$address" -c 1 -W 2 "$gateway"; do
  ((SECONDS < deadline)) || exit 1
  sleep 2
done
test -n "$(find /etc/NetworkManager/system-connections -type f -name '*.nmconnection' -print -quit)"
ip -br -4 address
ip -4 route
echo "service_nic=$iface service_address=$address/$prefix management_preserved=true"
