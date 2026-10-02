#!/usr/bin/env bash
set -euo pipefail

# Runs on ns1. DNS-only listener for morgans.lan. Does not take DHCP.
# Does not write IONOS.
## Future note this file should have a final .j2 suffix and be realized by jinja not hard coded, not from auzie01 lol
conf_src="${1:-/tmp/bkc-okd-morgans-lan.dnsmasq}"
unit=/etc/systemd/system/bkc-morgans-lan-dns.service
#ns1_lab="{% ns1_lab %}"
# this line is good but the one above is more accurate, bkc then realizes the template, delivers, chmods, executes, measures then removes it.
ns1_lab="${BKC_OKD_DNS:-10.20.0.10}"
#lease="{% lease %}"
lease="${BKC_OKD_RENDEZVOUS_IP:-10.20.0.241}"
#edge="{% edge %}"
edge_ip="${BKC_OKD_EDGE:-192.168.1.15}"
#base_domain="{% base_domain %}"
base_domain="${BKC_OKD_BASE_DOMAIN:-morgans.lan}"
#cluster_name="{% cluster_name %}"
cluster_name="${BKC_OKD_CLUSTER_NAME:-openshift01}"

if [[ ! -s "$conf_src" ]]; then
  echo "REFUSE: missing ${conf_src}" >&2
  exit 2
fi
if ! command -v dnsmasq >/dev/null 2>&1; then
  echo "REFUSE: dnsmasq is not installed on ns1" >&2
  exit 2
fi

install -d -m 0755 /etc/bkc
dnsmasq --test --conf-file="$conf_src"
if [[ -f /etc/bkc/bkc-okd-morgans-lan.dnsmasq ]]; then
  cp -a /etc/bkc/bkc-okd-morgans-lan.dnsmasq "/etc/bkc/bkc-okd-morgans-lan.dnsmasq.bak-$(date +%Y%m%d%H%M%S)"
fi
install -m 0644 "$conf_src" /etc/bkc/bkc-okd-morgans-lan.dnsmasq
rm -f /etc/dnsmasq.d/bkc-okd-sno.conf

cat >"$unit" <<'EOF'
[Unit]
Description=BKC local morgans.lan DNS for OKD
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/usr/sbin/dnsmasq -k --conf-file=/etc/bkc/bkc-okd-morgans-lan.dnsmasq
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now bkc-morgans-lan-dns.service
systemctl restart bkc-morgans-lan-dns.service
sleep 1
systemctl is-active bkc-morgans-lan-dns.service

if command -v dig >/dev/null 2>&1; then
  api="$(dig @"$ns1_lab" +short +time=2 "api.${cluster_name}.${base_domain}" A | tail -1)"
  edge="$(dig @"$ns1_lab" +short +time=2 "sft-console.${base_domain}" A | tail -1)"
  api_int="$(dig @"$ns1_lab" +short +time=2 "api-int.${cluster_name}.${base_domain}" A | tail -1)"
  app="$(dig @"$ns1_lab" +short +time=2 "bkc-probe.apps.${cluster_name}.${base_domain}" A | tail -1)"
  unexpected="$(dig @"$ns1_lab" +short +time=2 "validateNoWildcardDNS.${cluster_name}.${base_domain}" A)"
  test "$api_int" = "$lease"
  test "$app" = "$lease"
  test -z "$unexpected"
else
  api="$(getent ahostsv4 "api.${cluster_name}.${base_domain}" | awk '{print $1; exit}')"
  edge="$(getent ahostsv4 "sft-console.${base_domain}" | awk '{print $1; exit}')"
fi
echo "okd_local_dns=${base_domain} ns=${ns1_lab} api=${api} edge=${edge}"
test "$api" = "$lease"
test "$edge" = "$edge_ip"
