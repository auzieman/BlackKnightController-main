#!/bin/sh
set -eu

mac=${BKC_SERVER2_MAC:-20:04:0f:e9:70:40}
lease=${BKC_SERVER2_LEASE:-10.20.0.241}
http_host=${BKC_SERVER2_HTTP_HOST:-10.20.0.10}
forbidden=${BKC_SERVER2_FORBIDDEN_IP:-10.20.0.114}
ipxe_path=${BKC_SERVER2_IPXE_PATH:-/srv/pxe/server2-trixie.ipxe}
preseed_path=${BKC_SERVER2_PRESEED_PATH:-/srv/pxe/preseed/server2-trixie.cfg}
fragment=${BKC_SERVER2_DHCP_FRAGMENT:-/etc/dhcp/dhcpd.d/bkc-server2-trixie-one-shot.conf}
main=${BKC_SERVER2_DHCP_MAIN:-/etc/dhcp/dhcpd.conf}
repo_root=${BKC_REPO_ROOT:-/opt/blackknightcontroller}

case "$mac" in
  20:04:0f:e9:70:40) ;;
  *) echo "refusing unexpected Server2 MAC: $mac" >&2; exit 2 ;;
esac

case "$lease" in
  "$forbidden")
    echo "refusing to bind PXE lease $forbidden; that address is the ESXi/147 conflict." >&2
    exit 2
    ;;
esac

if ip -4 addr show | grep -q " ${forbidden}/"; then
  echo "refusing to arm PXE while $forbidden is local on this host." >&2
  exit 3
fi

kernel_url="http://${http_host}/netboot/debian/trixie/amd64/linux"
initrd_url="http://${http_host}/netboot/debian/trixie/amd64/initrd.gz"
curl -fsSI "$kernel_url" >/dev/null
curl -fsSI "$initrd_url" >/dev/null

install -d -m 0755 "$(dirname "$ipxe_path")" "$(dirname "$preseed_path")" "$(dirname "$fragment")"

if [ -f "${repo_root}/pipelines/baremetal-openshift-lab-prepare/templates/server2-trixie.ipxe" ]; then
  install -m 0644 "${repo_root}/pipelines/baremetal-openshift-lab-prepare/templates/server2-trixie.ipxe" "$ipxe_path"
  install -m 0644 "${repo_root}/pipelines/baremetal-openshift-lab-prepare/templates/server2-trixie.cfg" "$preseed_path"
  install -m 0644 "${repo_root}/pipelines/baremetal-openshift-lab-prepare/templates/server2-trixie.conf" "$fragment"
else
  echo "repo templates missing at ${repo_root}; write from this tree first." >&2
  exit 4
fi

include_line="include \"${fragment}\";"
grep -Fq "$include_line" "$main" || printf '\n%s\n' "$include_line" >>"$main"

# Do not leave the ESXi or Proxmox one-shots armed on the same MAC.
sed -i \
  -e '\|include "/etc/dhcp/dhcpd.d/bkc-esxi-one-shot.conf";|d' \
  -e '\|include "/etc/dhcp/dhcpd.d/bkc-server2-proxmox-one-shot.conf";|d' \
  "$main"

command -v restorecon >/dev/null 2>&1 && restorecon "$ipxe_path" "$preseed_path" "$fragment" || true
# restorecon leaves new names as var_t; nginx needs httpd_sys_content_t.
if command -v chcon >/dev/null 2>&1; then
  [ -f /srv/pxe/debian-trixie.ipxe ] && chcon --reference=/srv/pxe/debian-trixie.ipxe "$ipxe_path"
  [ -f /srv/pxe/preseed/r630-openstack-01-trixie.cfg ] && chcon --reference=/srv/pxe/preseed/r630-openstack-01-trixie.cfg "$preseed_path"
fi
dhcpd -t -cf "$main"
systemctl restart dhcpd
systemctl is-active --quiet dhcpd
curl -fsS "http://${http_host}/pxe/server2-trixie.ipxe" >/dev/null
curl -fsS "http://${http_host}/pxe/preseed/server2-trixie.cfg" >/dev/null
echo "server2_trixie_one_shot_pxe=armed mac=${mac} lease=${lease}"
