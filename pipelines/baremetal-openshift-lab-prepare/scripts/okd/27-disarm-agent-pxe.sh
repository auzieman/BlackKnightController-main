#!/usr/bin/env bash
set -euo pipefail
# Keep DHCP identity and DNS after the agent starts; remove installer boot intent.
mac="${BKC_OKD_BOOT_MAC:-20:04:0f:e9:70:40}"
lease="${BKC_OKD_RENDEZVOUS_IP:-10.20.0.241}"
dns="${BKC_OKD_DNS:-10.20.0.10}"
[[ "$mac" == "20:04:0f:e9:70:40" && "$lease" == "10.20.0.241" ]]
cat >/etc/dhcp/dhcpd.d/bkc-server2-okd.conf <<EOF
# Server2 OKD: persistent lease after agent handoff. No installer boot filename.
host server2-okd {
  hardware ethernet ${mac};
  fixed-address ${lease};
  option domain-name-servers ${dns};
  option host-name "openshift01";
}
EOF
dhcpd -t -cf /etc/dhcp/dhcpd.conf
systemctl restart dhcpd
systemctl is-active --quiet dhcpd
echo "okd_pxe=disarmed lease=${lease} dns=${dns}"
