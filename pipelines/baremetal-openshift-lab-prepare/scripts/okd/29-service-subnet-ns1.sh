#!/usr/bin/env bash
set -euo pipefail
export BKC_SERVICE_NS1="${BKC_SERVICE_NS1:-192.168.2.10}"
export BKC_SERVICE_ADDRESS="${BKC_SERVICE_ADDRESS:-192.168.2.241}"
export BKC_SERVICE_CIDR="${BKC_SERVICE_CIDR:-192.168.2.0/24}"
export BKC_SERVICE_MAC="${BKC_SERVICE_MAC:-20:04:0f:e9:70:41}"
profile="${BKC_NS1_LAB_PROFILE:-Wired connection 2}"
iface="${BKC_NS1_LAB_INTERFACE:-ens19}"
work=$(mktemp -d /etc/dhcp/bkc-service-XXXXXX)
export work
python3 - <<'INNER'
import ipaddress, os, pathlib, re
w=pathlib.Path(os.environ['work'])
p=pathlib.Path('/etc/dhcp/dhcpd.d/bkc-provisioning.conf')
s=p.read_text()
net=ipaddress.ip_network(os.environ['BKC_SERVICE_CIDR'])
for key in ('BKC_SERVICE_NS1','BKC_SERVICE_ADDRESS'):
    assert ipaddress.ip_address(os.environ[key]) in net
mac=os.environ['BKC_SERVICE_MAC']
assert re.fullmatch(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}',mac)
if 'shared-network bkc-lab-flat' not in s:
    assert 'shared-network' not in s, 'Review existing shared network before modifying DHCP'
    match=re.search(r'subnet 10\.20\.0\.0 netmask 255\.255\.255\.0 \{[^{}]*\}',s)
    assert match, 'Expected management subnet declaration not found'
    extra=f"""
shared-network bkc-lab-flat {{
{match.group()}
subnet {net.network_address} netmask {net.netmask} {{
  option subnet-mask {net.netmask};
  option broadcast-address {net.broadcast_address};
  option routers {os.environ['BKC_SERVICE_NS1']};
  option domain-name-servers 10.20.0.10;
}}
host server2-okd-service {{
  hardware ethernet {mac};
  fixed-address {os.environ['BKC_SERVICE_ADDRESS']};
}}
}}
"""
    s=s[:match.start()]+extra+s[match.end():]
else:
    assert f"fixed-address {os.environ['BKC_SERVICE_ADDRESS']};" in s
    assert f'subnet {net.network_address} netmask {net.netmask}' in s
(w/'provisioning.conf').write_text(s)
main=pathlib.Path('/etc/dhcp/dhcpd.conf').read_text()
(w/'dhcpd.conf').write_text(main.replace(str(p),str(w/'provisioning.conf')))
INNER
dhcpd -t -cf "$work/dhcpd.conf"
cp -a /etc/dhcp/dhcpd.d/bkc-provisioning.conf "$work/provisioning.before"
nmcli -g ipv4.addresses connection show "$profile" > "$work/ns1-addresses.before"
prefix="${BKC_SERVICE_CIDR#*/}"
address="${BKC_SERVICE_NS1}/${prefix}"
if ! ip -4 address show dev "$iface" | grep -Fq "inet $address "; then
  arping -D -I "$iface" -c 2 -w 3 "$BKC_SERVICE_NS1"
  nmcli connection modify "$profile" +ipv4.addresses "$address"
  nmcli device reapply "$iface"
fi
install -m 0644 "$work/provisioning.conf" /etc/dhcp/dhcpd.d/bkc-provisioning.conf
if ! systemctl restart dhcpd; then
  cp -a "$work/provisioning.before" /etc/dhcp/dhcpd.d/bkc-provisioning.conf
  systemctl restart dhcpd
  echo "FAIL: DHCP restored; additive ns1 address retained for inspection" >&2
  exit 1
fi
systemctl is-active dhcpd
ip -br -4 address show dev "$iface"
echo "service_subnet=$BKC_SERVICE_CIDR service_host=$BKC_SERVICE_ADDRESS backup=$work"
