#!/usr/bin/env bash
set -euo pipefail

# Runs on ns1. ISO already at /srv/pxe/okd-agent.iso. Boots server2 from it.
# UEFI + virtual CD. Cattle: Trixie is gone after this cycle.

#bmc="{% bmc %}"
bmc="${BKC_OKD_BMC:-10.20.0.102}"
#iso_url="{% iso_url %}"
iso_url="${BKC_OKD_ISO_URL:-http://10.20.0.10/pxe/okd-agent.iso}"
#iso_path="{% iso_path %}"
iso_path="${BKC_OKD_ISO_PATH:-/srv/pxe/okd-agent.iso}"
pw="${BKC_IPMI_PASSWORD:-}"

if [[ -z "$pw" ]]; then
  pw="$(cat /root/.secrets/lab-ipmi-root-password)"
fi
if [[ ! -s "$iso_path" ]]; then
  echo "FAIL: missing ${iso_path}" >&2
  exit 2
fi

command -v restorecon >/dev/null 2>&1 && restorecon "$iso_path" || true
if command -v chcon >/dev/null 2>&1 && [[ -f /srv/pxe/debian-trixie.ipxe ]]; then
  chcon --reference=/srv/pxe/debian-trixie.ipxe "$iso_path" || true
fi
curl -fsSI "$iso_url" >/dev/null
echo "okd_iso_http=ok $(stat -c%s "$iso_path") ${iso_url}"

auth=(-k -u "root:${pw}")
redfish="https://${bmc}/redfish/v1"

# SCOS/agent wants UEFI. Best-effort; still boot the ISO if this PATCH is noisy.
curl -sS "${auth[@]}" -X PATCH \
  -H 'Content-Type: application/json' \
  "${redfish}/Systems/System.Embedded.1/Bios/Settings" \
  -d '{"Attributes":{"BootMode":"Uefi"}}' >/tmp/bkc-okd-bios.json || true
echo "okd_bios_uefi_attempted=yes"

# Eject then insert HTTP virtual CD. iDRAC 8/9 accept one of these shapes.
curl -sS "${auth[@]}" -X POST \
  -H 'Content-Type: application/json' \
  "${redfish}/Managers/iDRAC.Embedded.1/VirtualMedia/CD/Actions/VirtualMedia.EjectMedia" \
  -d '{}' >/tmp/bkc-okd-eject.json || true
if ! curl -sS -f "${auth[@]}" -X POST \
  -H 'Content-Type: application/json' \
  "${redfish}/Managers/iDRAC.Embedded.1/VirtualMedia/CD/Actions/VirtualMedia.InsertMedia" \
  -d "{\"Image\":\"${iso_url}\",\"Inserted\":true,\"WriteProtected\":true}"; then
  curl -sS -f "${auth[@]}" -X POST \
    -H 'Content-Type: application/json' \
    "${redfish}/Managers/iDRAC.Embedded.1/VirtualMedia/CD/Actions/VirtualMedia.InsertMedia" \
    -d "{\"Image\":\"${iso_url}\",\"TransferProtocolType\":\"HTTP\"}"
fi
echo "okd_virtual_cd=inserted"

curl -sS -f "${auth[@]}" -X PATCH \
  -H 'Content-Type: application/json' \
  "${redfish}/Systems/System.Embedded.1" \
  -d '{"Boot":{"BootSourceOverrideTarget":"Cd","BootSourceOverrideEnabled":"Once"}}'
echo "okd_boot_once=Cd"

state="$(ipmitool -I lanplus -H "$bmc" -U root -P "$pw" chassis power status || true)"
echo "$state"
case "$state" in
  *on*) ipmitool -I lanplus -H "$bmc" -U root -P "$pw" chassis power cycle ;;
  *) ipmitool -I lanplus -H "$bmc" -U root -P "$pw" chassis power on ;;
esac
echo "okd_agent_boot=cycled cattle=server2"
