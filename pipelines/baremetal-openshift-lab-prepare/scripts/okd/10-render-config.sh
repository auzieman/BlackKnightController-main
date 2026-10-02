#!/usr/bin/env bash
set -euo pipefail

# Render SNO install-config + agent-config. Empty pull secret is OKD.
dest="${BKC_OKD_DIR:-/var/lib/bkc/okd}"
cluster="${dest}/cluster"
#base_domain="{% base_domain %}"
base_domain="${BKC_OKD_BASE_DOMAIN:-morgans.lan}"
#name="{% cluster_name %}"
name="${BKC_OKD_CLUSTER_NAME:-openshift01}"
#rendezvous="{% lease %}"
rendezvous="${BKC_OKD_RENDEZVOUS_IP:-10.20.0.241}"
#mac="{% mac %}"
mac="${BKC_OKD_BOOT_MAC:-20:04:0f:e9:70:40}"
#iface="{% boot_iface %}"
iface="${BKC_OKD_BOOT_IFACE:-eno1}"
#ns1_lab="{% ns1_lab %}"
ns1_lab="${BKC_OKD_DNS:-10.20.0.10}"
#gateway="{% gateway %}"
gateway="${BKC_OKD_GATEWAY:-10.20.0.9}"
#machine_cidr="{% machine_cidr %}"
machine_cidr="${BKC_OKD_MACHINE_CIDR:-10.20.0.0/24}"
ssh_key="${BKC_OKD_SSH_KEY:-}"

if [[ -z "$ssh_key" && -f /root/.ssh/authorized_keys ]]; then
  ssh_key="$(head -1 /root/.ssh/authorized_keys)"
fi
if [[ -z "$ssh_key" ]]; then
  echo "REFUSE: no BKC ssh public key to embed in install-config" >&2
  exit 2
fi

install -d -m 0755 "$cluster"
# Keep a generated cluster dir; do not reuse a failed install-state.
if [[ -f "$cluster/.openshift_install_state.json" && "${BKC_OKD_RESET_CLUSTER_DIR:-0}" == "1" ]]; then
  rm -rf "$cluster"
  install -d -m 0755 "$cluster"
fi

cat >"$cluster/install-config.yaml" <<EOF
apiVersion: v1
baseDomain: ${base_domain}
metadata:
  name: ${name}
compute:
- name: worker
  replicas: 0
controlPlane:
  name: master
  replicas: 1
networking:
  clusterNetwork:
  - cidr: 10.128.0.0/14
    hostPrefix: 23
  machineNetwork:
  - cidr: ${machine_cidr}
  serviceNetwork:
  - 172.30.0.0/16
  networkType: OVNKubernetes
platform:
  none: {}
pullSecret: '{"auths":{"fake":{"auth":"Zm9vOmJhcg=="}}}'
sshKey: |
  ${ssh_key}
EOF

# DHCP + rendezvousIP. No networkConfig → no nmstatectl on the factory host.
# Lease/MAC stay on ns1 DHCP (.241). Optional static NM later if needed.
cat >"$cluster/agent-config.yaml" <<EOF
apiVersion: v1alpha1
kind: AgentConfig
metadata:
  name: ${name}
rendezvousIP: ${rendezvous}
hosts:
- hostname: openshift01
  role: master
  interfaces:
  - name: ${iface}
    macAddress: ${mac}
EOF

cat >"$dest/console-expect.json" <<EOF
{
  "provider": "okd",
  "cluster": "${name}",
  "base_domain": "${base_domain}",
  "api": "https://api.${name}.${base_domain}:6443",
  "console": "https://console-openshift-console.apps.${name}.${base_domain}",
  "edge": "https://sft-console.${base_domain}",
  "virt_ui": "Console → Virtualization",
  "rendezvous": "${rendezvous}"
}
EOF

echo "okd_config=ok api=api.${name}.${base_domain} console=console-openshift-console.apps.${name}.${base_domain}"
