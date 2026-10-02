#!/usr/bin/env bash
set -uo pipefail
# Read-only node inspection; unavailable services remain visible in the receipt.
echo "node=$(hostname) run_id=${BKC_RUN_ID:-unknown}"
uptime
head -2 /etc/os-release
cat /proc/cmdline
ip -br -4 address
ip -4 route show default
free -h
test ! -c /dev/kvm || echo hardware_virtualization=available
systemctl --failed --no-pager
for unit in bootkube machine-config-daemon-firstboot kubelet crio; do
  echo "service=$unit"
  systemctl is-active "$unit" || true
  journalctl -u "$unit" -n 5 --no-pager | sed -E '/password|bearer |token=|pull.secret/I s/.*/[credential-bearing line omitted]/'
done
