#!/usr/bin/env bash
set -euo pipefail

# Runs on the edge BKC worker. Status or reset server2 (wipe ESXi via Trixie PXE).
# Does not claim kube1/2/3. Does not touch VM145 or the R730.

stage="${1:-${BKC_INPUT_ACTION:-standup}}"
action="${BKC_INPUT_ACTION:-standup}"
case "$stage" in
  dispatch|configure-okd-storage|configure-service-network|apply-lab-dns|build-okd-agent-iso|boot-okd-metal|wait-okd-install|enable-okd-virt|verify-okd-console|finish|build-pxe|boot-pxe|build-iso|standup|status|reset|prove|host-prep|dns|cluster|virt|console) ;;
  *)
    echo "Use standup (default) or a recovery action. Got: $stage" >&2
    exit 2
    ;;
esac
skip_file="/tmp/bkc-okd-run-${BKC_RUN_ID:-none}.skip-standup"

here="$(cd "$(dirname "$0")" && pwd)"
key="${LAB_SSH_IDENTITY:-/app/keys/bkc_id_rsa}"
known="${LAB_SSH_KNOWN_HOSTS:-/tmp/bkc-server2-reset-known_hosts}"
#pve="{% pve %}"
pve="${LAB_PVE:-root@10.20.0.9}"
#ns1="{% ns1 %}"
ns1="${LAB_NS1:-root@192.168.1.10}"
#bmc="{% bmc %}"
bmc="10.20.0.102"
#mac="{% mac %}"
mac="20:04:0f:e9:70:40"
#lease="{% lease %}"
lease="10.20.0.241"
#forbidden_ips="{% forbidden_ips %}"
forbidden_ips="192.168.1.14 192.168.1.59 192.168.1.239 10.20.0.114"
#forbidden="{% forbidden %}"
forbidden="10.20.0.114"
#vm147="{% vm147 %}"
vm147=147
#okd_build="{% okd_build %}"
okd_build="${LAB_OKD_BUILD:-root@10.20.0.130}"
#ns1_lab="{% ns1_lab %}"
ns1_lab="10.20.0.10"
#edge="{% edge %}"
edge="192.168.1.15"
#base_domain="{% base_domain %}"
base_domain="morgans.lan"

ssh_lab() {
  ssh \
    -i "$key" \
    -o IdentitiesOnly=yes \
    -o BatchMode=yes \
    -o ConnectTimeout=12 \
    -o StrictHostKeyChecking=accept-new \
    -o UserKnownHostsFile="$known" \
    "$@"
}

ipmi_pw() {
  ssh_lab "$ns1" "cat /root/.secrets/lab-ipmi-root-password"
}

ipmi() {
  local pw args
  pw="$(ipmi_pw)"
  args=("$@")
  ssh_lab "$ns1" "read -r pw; ipmitool -I lanplus -H ${bmc} -U root -P \"\$pw\" ${args[*]}" <<<"$pw"
}

show_status() {
  echo "host: $(hostname) run_id=${BKC_RUN_ID:-unset}"
  echo "target: server2 MAC ${mac} lease ${lease} bmc ${bmc}"
  echo
  echo "147 ens18 / kube1 LAN:"
  ssh_lab "$pve" "qm guest cmd ${vm147} network-get-interfaces" | grep -E 'ens1|"ip-address"' || true
  echo
  echo "reachability from ns1:"
  for name_ip in "esxi-or-114:${forbidden}" "pxe-lease:${lease}" "esxi-swarm-121:10.20.0.121" "kube1-lan:192.168.1.14"; do
    label="${name_ip%%:*}"
    ip="${name_ip##*:}"
    if ssh_lab "$ns1" "ping -c1 -W1 ${ip} >/dev/null"; then
      printf '  %-18s %s up\n' "$label" "$ip"
    else
      printf '  %-18s %s down\n' "$label" "$ip"
    fi
  done
  echo
  echo "server2 BMC:"
  ipmi chassis power status || true
  echo
  echo "pxe fragment on ns1:"
  ssh_lab "$ns1" "grep -n server2-trixie /etc/dhcp/dhcpd.conf || echo '  not included'; test -f /etc/dhcp/dhcpd.d/bkc-server2-trixie-one-shot.conf && echo '  fragment present' || echo '  fragment missing'"
}

release_147_114() {
  # RETIRED 2026-11-29: server2 is decommissioned and 10.20.0.114 is free. This step left VM 147
  # (kube1) with net0 link_down=1 and no default route after a cold boot. Do not re-run it.
  echo "release_147_114 is retired (see operator/exception-receipts/2026-11-29-edge-kube-start.md)" >&2; return 1
  echo "releasing ${forbidden} from 147 ens18 (keep 192.168.1.14)"
  echo "PVE: hold net0/vmbr20 link down so DHCP cannot reclaim ${forbidden}"
  ssh_lab "$pve" "qm set ${vm147} --net0 virtio=5A:90:0E:FF:AF:96,bridge=vmbr20,firewall=1,link_down=1"
  ssh_lab "$pve" "qm guest exec ${vm147} -- /bin/bash -c 'ip addr del ${forbidden}/24 dev ens18 2>/dev/null || true; dhclient -r ens18 2>/dev/null || true; ip link set ens18 down; ip -br a'" || true
  sleep 2
  if ssh_lab "$pve" "qm guest cmd ${vm147} network-get-interfaces" | grep -q "${forbidden}"; then
    echo "FAIL: 147 still holds ${forbidden}" >&2
    exit 3
  fi
  if ! ssh_lab "$pve" "qm guest cmd ${vm147} network-get-interfaces" | grep -q "192.168.1.14"; then
    echo "FAIL: kube1 LAN 192.168.1.14 missing after release" >&2
    exit 3
  fi
  echo "147 dropped ${forbidden}; kube1 LAN still 192.168.1.14"
}

arm_pxe() {
  echo "arming server2 Trixie one-shot on ns1"
  ssh_lab "$ns1" "mkdir -p /tmp/bkc-server2-trixie/pipelines/baremetal-openshift-lab-prepare/templates /tmp/bkc-server2-trixie/pipelines/baremetal-openshift-lab-prepare/scripts"
  scp -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$known" \
    "$here/../templates/server2-trixie.ipxe" \
    "$here/../templates/server2-trixie.cfg" \
    "$here/../templates/server2-trixie.conf" \
    "${ns1}:/tmp/bkc-server2-trixie/pipelines/baremetal-openshift-lab-prepare/templates/"
  scp -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$known" \
    "$here/arm-server2-trixie-pxe.sh" \
    "${ns1}:/tmp/bkc-server2-trixie/pipelines/baremetal-openshift-lab-prepare/scripts/"
  ssh_lab "$ns1" "BKC_REPO_ROOT=/tmp/bkc-server2-trixie bash /tmp/bkc-server2-trixie/pipelines/baremetal-openshift-lab-prepare/scripts/arm-server2-trixie-pxe.sh"
}

pxe_reset() {
  echo "IPMI legacy PXE + cycle server2 ${bmc} (ESXi was BIOS, not UEFI)"
  local pw
  pw="$(ipmi_pw)"
  ssh_lab "$ns1" "read -r pw
    ipmitool -I lanplus -H ${bmc} -U root -P \"\$pw\" chassis bootdev pxe
    state=\$(ipmitool -I lanplus -H ${bmc} -U root -P \"\$pw\" chassis power status || true)
    echo \"\$state\"
    case \"\$state\" in
      *on*) ipmitool -I lanplus -H ${bmc} -U root -P \"\$pw\" chassis power cycle ;;
      *) ipmitool -I lanplus -H ${bmc} -U root -P \"\$pw\" chassis power on ;;
    esac
  " <<<"$pw"
}

reset() {
  echo "=== server2 reset: wipe ESXi, Trixie one-shot, lease ${lease} ==="
  echo "does not claim kube1/2/3; does not touch 145 or r730"
  release_147_114
  arm_pxe
  pxe_reset
  echo
  echo "PXE armed and chassis cycled. Installer lease ${lease}."
  echo "Edge esxi.* links will be dead until Trixie is up; retarget after."
  show_status
}

disarm_pxe() {
  echo "disarming server2 Trixie one-shot on ns1"
  ssh_lab "$ns1" "mkdir -p /tmp/bkc-server2-trixie/pipelines/baremetal-openshift-lab-prepare/scripts"
  scp -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$known" \
    "$here/disarm-server2-trixie-pxe.sh" \
    "${ns1}:/tmp/bkc-server2-trixie/pipelines/baremetal-openshift-lab-prepare/scripts/"
  ssh_lab "$ns1" "bash /tmp/bkc-server2-trixie/pipelines/baremetal-openshift-lab-prepare/scripts/disarm-server2-trixie-pxe.sh"
}

prove() {
  echo "=== server2 prove: BKC run_remote_command ${lease} then enroll + disarm ==="
  python3 - <<'PY'
import os
import shlex

from services.integration_store import load_integrations
from services.remote_ops import run_remote_command
from services.ssh_keys import read_key_pair

host = os.environ.get("BKC_INPUT_TARGET_HOST") or "10.20.0.241"
user = os.environ.get("BKC_INPUT_TARGET_USER") or "root"
password = os.environ.get("BKC_INPUT_TARGET_INSTALL_PASSWORD") or "changeme123"
facts = """set -e
hostname -f
. /etc/os-release; echo os=$PRETTY_NAME
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINT
cat /var/lib/bkc/base-provisioning.json
ip -br a
test -c /dev/kvm && echo kvm=yes || echo kvm=no
"""
print(run_remote_command(host=host, user=user, password=password, command=facts, timeout=30))
ssh = load_integrations()["ssh"]
pub = read_key_pair(ssh["private_key_path"], ssh["public_key_path"])["public_key"].strip()
if not pub:
    raise SystemExit("BKC public key missing")
enroll = (
    "set -e; mkdir -p /root/.ssh /home/auzieman/.ssh; "
    "touch /root/.ssh/authorized_keys /home/auzieman/.ssh/authorized_keys; "
    f"grep -Fqx {shlex.quote(pub)} /root/.ssh/authorized_keys || printf '%s\\n' {shlex.quote(pub)} >> /root/.ssh/authorized_keys; "
    f"grep -Fqx {shlex.quote(pub)} /home/auzieman/.ssh/authorized_keys || printf '%s\\n' {shlex.quote(pub)} >> /home/auzieman/.ssh/authorized_keys; "
    "chown -R auzieman:auzieman /home/auzieman/.ssh; "
    "chmod 700 /root/.ssh /home/auzieman/.ssh; "
    "chmod 600 /root/.ssh/authorized_keys /home/auzieman/.ssh/authorized_keys; "
    "echo enrolled=yes"
)
print(run_remote_command(host=host, user=user, password=password, command=enroll, timeout=30))
print(run_remote_command(host=host, user=user, command="echo key_login=ok; hostname -f", timeout=20))
PY
  disarm_pxe
  show_status
}

target_ssh() {
  ssh_lab -o ConnectTimeout=12 "root@${lease}" "$@"
}

host_prep() {
  echo "=== server2 host-prep: CNV kvm device, not libvirt ==="
  echo "VM UI is OpenShift Console → Virtualization after cluster+CNV"
  target_ssh bash -s <"$here/prepare-server2-metal-kvm.sh"
  show_status
}

configure_okd_storage() {
  stage_okd_scripts
  ssh_lab "$okd_build" "BKC_RUN_ID=${BKC_RUN_ID} ${factory_scripts}/31-storage.py"
}

collect_install_debug() {
  stage_okd_scripts
  ssh_lab "$okd_build" "${factory_scripts}/28-install-debug.py"
  # Separate trust file for the installed OS; installer-media host keys differ.
  known="${LAB_SSH_KNOWN_HOSTS:-/tmp/bkc-server2-installed-known_hosts}"
  if ! ssh_lab "core@${lease}" "true"; then
    echo "node_debug=unavailable target=${lease}; inspect factory status for installation or reboot phase"
    return
  fi
  scp -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$known" "$here/okd/28-node-debug.sh" "core@${lease}:/var/tmp/bkc-node-debug-${BKC_RUN_ID}.sh"
  ssh_lab "core@${lease}" "chmod 0755 /var/tmp/bkc-node-debug-${BKC_RUN_ID}.sh && sudo env BKC_RUN_ID=${BKC_RUN_ID} /var/tmp/bkc-node-debug-${BKC_RUN_ID}.sh"
}

configure_service_network() {
  local script
  script="$here/okd/29-service-subnet-ns1.sh"
  scp -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$known" "$script" "${ns1}:/tmp/bkc-service-subnet-${BKC_RUN_ID}.sh"
  ssh_lab "$ns1" "chmod 0755 /tmp/bkc-service-subnet-${BKC_RUN_ID}.sh && BKC_RUN_ID=${BKC_RUN_ID} /tmp/bkc-service-subnet-${BKC_RUN_ID}.sh"
  script="$here/okd/29-service-nic-agent.sh"
  scp -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$known" "$script" "core@${lease}:/var/tmp/bkc-service-nic-${BKC_RUN_ID}.sh"
  ssh_lab "core@${lease}" "chmod 0755 /var/tmp/bkc-service-nic-${BKC_RUN_ID}.sh && sudo env BKC_RUN_ID=${BKC_RUN_ID} /var/tmp/bkc-service-nic-${BKC_RUN_ID}.sh"
}

publish_okd_dns() {
  local conf script
  conf="$here/../templates/bkc-okd-morgans-lan.dnsmasq"
  script="$here/publish-okd-morgans-lan-dns.sh"
  echo "=== local morgans.lan DNS on ns1, not IONOS ==="
  test -s "$conf"
  test -s "$script"
  scp -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$known" \
    "$conf" "$script" \
    "${ns1}:/tmp/"
  ssh_lab "$ns1" "chmod +x /tmp/publish-okd-morgans-lan-dns.sh && bash /tmp/publish-okd-morgans-lan-dns.sh /tmp/bkc-okd-morgans-lan.dnsmasq"
  echo "okd_dns=${base_domain} ns1=${ns1_lab} edge=${edge}"
}

stage_okd_scripts() {
  factory_scripts="/var/lib/bkc/okd-runs/${BKC_RUN_ID:-manual}/scripts"
  if ssh_lab "$okd_build" "test -f ${factory_scripts}/.complete"; then return; fi
  ssh_lab "$okd_build" "install -d -m 0755 ${factory_scripts} /var/lib/bkc/okd"
  scp -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$known" \
    "$here/okd/"*.sh "$here/okd/"*.py "${okd_build}:${factory_scripts}/"
  ssh_lab "$okd_build" "chmod +x ${factory_scripts}/*.sh ${factory_scripts}/*.py && touch ${factory_scripts}/.complete"
}

okd_pubkey() {
  if [[ -f /app/keys/bkc_id_rsa.pub ]]; then
    cat /app/keys/bkc_id_rsa.pub
    return
  fi
  ssh-keygen -y -f "$key"
}

publish_okd_iso() {
  echo "copying agent ISO from r730 factory to ns1 HTTP"
  ssh_lab "$okd_build" "test -s /var/lib/bkc/okd/cluster/agent.x86_64.iso"
  ssh_lab "$ns1" "install -d -m 0755 /srv/pxe"
  ssh_lab "$okd_build" "cat /var/lib/bkc/okd/cluster/agent.x86_64.iso" \
    | ssh_lab "$ns1" "cat >/srv/pxe/okd-agent.iso"
  ssh_lab "$ns1" "test -s /srv/pxe/okd-agent.iso && ls -lh /srv/pxe/okd-agent.iso"
}

boot_okd_agent() {
  echo "cattle: UEFI virtual-CD boot of OKD agent ISO, Trixie goes away"
  release_147_114
  scp -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$known" \
    "$here/okd/25-boot-agent-iso.sh" \
    "${ns1}:/tmp/bkc-okd-25-boot-agent-iso.sh"
  ssh_lab "$ns1" "chmod +x /tmp/bkc-okd-25-boot-agent-iso.sh && bash /tmp/bkc-okd-25-boot-agent-iso.sh"
}

require_okd_provider() {
  local provider
  provider="${BKC_INPUT_CLUSTER_PROVIDER:-okd}"
  if [[ "$provider" != "okd" ]]; then
    echo "REFUSE: OCP is the paid fork and needs a pull-secret. Queue cluster_provider=okd from the UI." >&2
    exit 8
  fi
}

skip_if_recovery() {
  if [[ -f "$skip_file" ]]; then
    echo "skip ${stage}; recovery already ran for ${BKC_RUN_ID:-unset}"
    exit 0
  fi
}

dispatch() {
  case "$action" in
    status) show_status; touch "$skip_file" ;;
    reset) reset; touch "$skip_file" ;;
    prove) prove; touch "$skip_file" ;;
    host-prep) host_prep; touch "$skip_file" ;;
    dns) publish_okd_dns; touch "$skip_file" ;;
    storage) configure_okd_storage; touch "$skip_file" ;;
    install-debug) collect_install_debug; touch "$skip_file" ;;
    install-status) stage_okd_scripts; ssh_lab "$okd_build" "${factory_scripts}/28-install-status.py"; touch "$skip_file" ;;
    service-network) configure_service_network; touch "$skip_file" ;;
    build-iso) build_okd_assets; touch "$skip_file" ;;
    build-pxe) build_okd_pxe; touch "$skip_file" ;;
    boot-pxe) boot_okd_pxe; touch "$skip_file" ;;
    virt) virt; touch "$skip_file" ;;
    console) console_check; touch "$skip_file" ;;
    standup|cluster|finish|"")
      rm -f "$skip_file"
      echo "standup=continue dns -> iso -> boot"
      ;;
    *)
      echo "REFUSE: unknown action ${action}" >&2
      exit 2
      ;;
  esac
}

build_okd_assets() {
  local pub
  require_okd_provider
  echo "=== build agent ISO on ${okd_build} ==="
  stage_okd_scripts
  if ssh_lab "$okd_build" "test -s /var/lib/bkc/okd/cluster/.openshift_install_state.json"; then
    ssh_lab "$okd_build" "test -s /var/lib/bkc/okd/cluster/agent.x86_64.iso" || { echo "REFUSE: existing installer state has no ISO; recover artifacts without resetting cluster identity" >&2; return 2; }
    echo "okd_cluster_assets=reused existing installer state and ISO preserved"
    return
  fi
  pub="$(okd_pubkey)"
  ssh_lab "$okd_build" "set -euo pipefail
    export BKC_OKD_SSH_KEY=$(printf '%q' "$pub")
    export BKC_OKD_BASE_DOMAIN=morgans.lan
    export BKC_OKD_CLUSTER_NAME=openshift01
    export PATH=/usr/bin:/usr/sbin:/bin:/sbin
    bash ${factory_scripts}/00-fetch-tools.sh
    bash ${factory_scripts}/10-render-config.sh
    bash ${factory_scripts}/20-agent-image.sh"
  echo "okd_cluster_assets=ready"
}

build_okd_pxe() {
  stage_okd_scripts
  ssh_lab "$okd_build" "bash ${factory_scripts}/21-agent-pxe.sh"
}

boot_okd_pxe() {
  local destructive
  destructive="$(printf '%s' "${BKC_INPUT_ENABLE_DESTRUCTIVE_OKD:-false}" | tr '[:upper:]' '[:lower:]')"
  [[ "$destructive" == true || "$destructive" == 1 ]] || { echo "REFUSE: boot-pxe requires destructive OKD reimage" >&2; return 8; }
  ssh_lab "$ns1" "install -d -m 0755 /srv/pxe/okd"
  ssh_lab "$okd_build" "tar -C /var/lib/bkc/okd/cluster/boot-artifacts -cf - ." | ssh_lab "$ns1" "tar -C /srv/pxe/okd -xf -"
  scp -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$known" \
    "$here/okd/26-prepare-agent-pxe.sh" "${ns1}:/tmp/bkc-okd-26-prepare-agent-pxe.sh"
  ssh_lab "$ns1" "chmod 0755 /tmp/bkc-okd-26-prepare-agent-pxe.sh && bash /tmp/bkc-okd-26-prepare-agent-pxe.sh"
  # Current server2 BootMode=Bios, verified through RACADM. Match firmware.
  ssh-keygen -R "$lease" -f "$known" >/dev/null 2>&1 || true
  ipmi chassis bootdev pxe
  ipmi chassis power cycle
  echo "okd_agent_boot=pxe firmware=Bios host=server2"
  local deadline=$((SECONDS + 900))
  until ssh_lab "core@${lease}" "test -f /etc/assisted/agent-installer.env && test -e /run/ostree-booted && hostname"; do
    (( SECONDS < deadline )) || { echo "FAIL: agent SSH handoff timed out; inspect boot evidence before retry" >&2; return 9; }
    sleep 15
  done
  scp -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$known" \
    "$here/okd/27-disarm-agent-pxe.sh" "${ns1}:/tmp/bkc-okd-27-disarm-agent-pxe.sh"
  ssh_lab "$ns1" "chmod 0755 /tmp/bkc-okd-27-disarm-agent-pxe.sh && bash /tmp/bkc-okd-27-disarm-agent-pxe.sh"
  echo "okd_agent_handoff=verified installer_pxe=disarmed"
}

boot_okd_metal() {
  local destructive
  require_okd_provider
  destructive="$(printf '%s' "${BKC_INPUT_ENABLE_DESTRUCTIVE_OKD:-false}" | tr '[:upper:]' '[:lower:]')"
  echo "=== boot OKD agent destructive=${destructive} ==="
  if [[ "$destructive" != "true" && "$destructive" != "1" && "$destructive" != "yes" ]]; then
    echo "REFUSE: standup boot needs Destructive OKD reimage checked. DNS and ISO stages already ran." >&2
    exit 8
  fi
  publish_okd_iso
  boot_okd_agent
  echo "okd_agent=booting next=virt then console after API"
}

cluster() {
  publish_okd_dns
  build_okd_assets
  boot_okd_metal
}

virt() {
  echo "=== server2 virt: HCO for Console Virtualization ==="
  stage_okd_scripts
  ssh_lab "$okd_build" "bash ${factory_scripts}/30-virt.sh"
}

console_check() {
  echo "=== server2 console ==="
  stage_okd_scripts
  ssh_lab "$okd_build" "bash ${factory_scripts}/40-console.sh"
}

echo "=== server2-openshift stage=${stage} action=${action} run_id=${BKC_RUN_ID:-unset} ==="
case "$stage" in
  dispatch) dispatch ;;
  apply-lab-dns) skip_if_recovery; [[ "$action" == finish ]] || publish_okd_dns ;;
  build-okd-agent-iso) skip_if_recovery; [[ "$action" == finish ]] || build_okd_assets ;;
  boot-okd-metal) skip_if_recovery; [[ "$action" == finish ]] || { build_okd_pxe; boot_okd_pxe; } ;;
  configure-service-network) skip_if_recovery; [[ "$action" == finish ]] || configure_service_network ;;
  wait-okd-install) skip_if_recovery; stage_okd_scripts; ssh_lab "$okd_build" "bash ${factory_scripts}/28-wait-install.sh" ;;
  enable-okd-virt) skip_if_recovery; virt ;;
  configure-okd-storage) skip_if_recovery; configure_okd_storage ;;
  verify-okd-console) skip_if_recovery; console_check ;;
  standup) cluster ;;
  status) show_status ;;
  reset) reset ;;
  prove) prove ;;
  host-prep) host_prep ;;
  dns) publish_okd_dns ;;
  build-iso) build_okd_assets ;;
  build-pxe) build_okd_pxe ;;
  boot-pxe) boot_okd_pxe ;;
  cluster) cluster ;;
  virt) virt ;;
  console) console_check ;;
esac
