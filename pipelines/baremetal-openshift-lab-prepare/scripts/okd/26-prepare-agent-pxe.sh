#!/usr/bin/env bash
set -euo pipefail
# Runs on ns1. Only server2's LOM receives this agent boot configuration.
mac="${BKC_OKD_BOOT_MAC:-20:04:0f:e9:70:40}"
lease="${BKC_OKD_RENDEZVOUS_IP:-10.20.0.241}"
dns="${BKC_OKD_DNS:-10.20.0.10}"
base="${BKC_OKD_PXE_URL:-http://10.20.0.10/pxe/okd}"
assets="${BKC_OKD_PXE_PATH:-/srv/pxe/okd}"
main=/etc/dhcp/dhcpd.conf
fragment=/etc/dhcp/dhcpd.d/bkc-server2-okd.conf
[[ "$mac" == "20:04:0f:e9:70:40" && "$lease" == "10.20.0.241" ]]
cd "$assets"
sha256sum -c SHA256SUMS
# tar preserves the installer's private directory mode; nginx needs traversal.
chmod 0755 "$assets"
chmod 0644 agent.x86_64-* agent.x86_64.ipxe SHA256SUMS
if command -v chcon >/dev/null; then chcon --reference=/srv/pxe/debian-trixie.ipxe "$assets" "$assets"/*; fi
for asset in agent.x86_64-vmlinuz agent.x86_64-initrd.img agent.x86_64-rootfs.img agent.x86_64.ipxe; do
  curl -fsSI "${base}/${asset}" >/dev/null
done
backup="${main}.bkc-okd-${BKC_RUN_ID:-$(date +%s)}"
cp -p "$main" "$backup"
cat >"$fragment" <<EOF
# Server2 OKD agent: persistent DHCP identity, with PXE until agent handoff.
host server2-okd {
  hardware ethernet ${mac};
  fixed-address ${lease};
  option domain-name-servers ${dns};
  option host-name "openshift01";
  next-server ${dns};
  if exists user-class and option user-class = "iPXE" {
    filename "${base}/agent.x86_64.ipxe";
  } elsif option arch = 00:07 or option arch = 00:09 {
    filename "ipxe-snponly-x86_64.efi";
  } else {
    filename "undionly.kpxe";
  }
}
EOF
sed -i \
  -e '\|include "/etc/dhcp/dhcpd.d/bkc-esxi-one-shot.conf";|d' \
  -e '\|include "/etc/dhcp/dhcpd.d/bkc-server2-proxmox-one-shot.conf";|d' \
  -e '\|include "/etc/dhcp/dhcpd.d/bkc-server2-trixie-one-shot.conf";|d' "$main"
grep -Fq "include \"${fragment}\";" "$main" || printf '\ninclude "%s";\n' "$fragment" >>"$main"
if ! dhcpd -t -cf "$main"; then cp -p "$backup" "$main"; exit 2; fi
systemctl restart dhcpd
systemctl is-active --quiet dhcpd
echo "okd_pxe=armed mac=${mac} lease=${lease} dns=${dns}"
