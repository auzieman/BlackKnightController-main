#!/usr/bin/env bash
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "This script must run as root." >&2
  exit 1
fi
here="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=refuse-if-build-host.sh
. "${here}/refuse-if-build-host.sh"

lan_if="${BKC_KUBE_LAN_IF:-ens19}"
role="${BKC_CLUSTER_ROLE:-lead}"
claim_members="${BKC_CLAIM_MEMBER_IPS:-0}"
kube1_ip="${BKC_KUBE1_IP:-192.168.1.14}"
kube2_ip="${BKC_KUBE2_IP:-192.168.1.59}"
kube3_ip="${BKC_KUBE3_IP:-192.168.1.239}"
prefix="${BKC_KUBE_LAN_PREFIX:-24}"

ip link set "${lan_if}" up
ip addr replace "${kube1_ip}/${prefix}" dev "${lan_if}"
if [[ "${claim_members}" == "1" || "${claim_members}" == "true" ]]; then
  ip addr replace "${kube2_ip}/${prefix}" dev "${lan_if}"
  ip addr replace "${kube3_ip}/${prefix}" dev "${lan_if}"
fi

if ! grep -q "iface ${lan_if} inet static" /etc/network/interfaces; then
  {
    printf '\nauto %s\niface %s inet static\n\taddress %s/%s\n' \
      "${lan_if}" "${lan_if}" "${kube1_ip}" "${prefix}"
    if [[ "${claim_members}" == "1" || "${claim_members}" == "true" ]]; then
      printf '\tup ip addr add %s/%s dev %s || true\n' "${kube2_ip}" "${prefix}" "${lan_if}"
      printf '\tup ip addr add %s/%s dev %s || true\n' "${kube3_ip}" "${prefix}" "${lan_if}"
      printf '\tdown ip addr del %s/%s dev %s || true\n' "${kube3_ip}" "${prefix}" "${lan_if}"
      printf '\tdown ip addr del %s/%s dev %s || true\n' "${kube2_ip}" "${prefix}" "${lan_if}"
    fi
  } >>/etc/network/interfaces
fi

hostnamectl set-hostname kube1.lab.auzietek.com
for pair in \
  "${kube1_ip} kube1.lab.auzietek.com kube1" \
  "${kube2_ip} kube2.lab.auzietek.com kube2" \
  "${kube3_ip} kube3.lab.auzietek.com kube3"
do
  ip_addr="${pair%% *}"
  names="${pair#* }"
  if grep -qE "[[:space:]]${names%% *}([[:space:]]|$)" /etc/hosts; then
    continue
  fi
  printf '%s\t%s\n' "${ip_addr}" "${names}" >>/etc/hosts
done

install -d -m 0755 /var/lib/bkc
cat >/var/lib/bkc/kube-slot.json <<EOF
{
  "slot": "kube1",
  "hostname": "kube1.lab.auzietek.com",
  "fqdn": "kube1.lab.auzietek.com",
  "lan_if": "${lan_if}",
  "kube1_ip": "${kube1_ip}",
  "kube2_ip": "${kube2_ip}",
  "kube3_ip": "${kube3_ip}",
  "later_role": "kube1",
  "cluster_role": "${role}",
  "claimed_member_ips": ${claim_members},
  "source_vms": [118, 124, 120],
  "source_state": "stopped-offline"
}
EOF

echo "BKC claimed kube1 on ${lan_if}. member_ips=${claim_members}"
