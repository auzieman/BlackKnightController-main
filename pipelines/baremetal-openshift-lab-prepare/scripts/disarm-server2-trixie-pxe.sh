#!/bin/sh
set -eu

fragment=${BKC_SERVER2_DHCP_FRAGMENT:-/etc/dhcp/dhcpd.d/bkc-server2-trixie-one-shot.conf}
main=${BKC_SERVER2_DHCP_MAIN:-/etc/dhcp/dhcpd.conf}

sed -i "\|include \"${fragment}\";|d" "$main"
if [ -f "$fragment" ]; then
  mv "$fragment" "${fragment}.disarmed-$(date +%Y%m%dT%H%M%S)"
fi

dhcpd -t -cf "$main"
systemctl restart dhcpd
systemctl is-active --quiet dhcpd
echo "server2_trixie_one_shot_pxe=disarmed"
