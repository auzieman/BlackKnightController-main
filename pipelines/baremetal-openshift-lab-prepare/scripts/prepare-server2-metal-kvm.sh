#!/usr/bin/env bash
set -euo pipefail

# CNV host prerequisites on r630-openshift-01.
# Product VM UI is OpenShift Console → Virtualization, not libvirt.
# Do not enable libvirtd. Do not kubeadm. Do not claim kube1/2/3 or .114.

if [[ "$(id -u)" -ne 0 ]]; then
  echo "This script must run as root." >&2
  exit 1
fi

host="$(hostname -s 2>/dev/null || hostname)"
case "$host" in
  r630-openshift-01) ;;
  *)
    echo "REFUSE: expected r630-openshift-01, got ${host}" >&2
    exit 2
    ;;
esac

#forbidden_ips="{% forbidden_ips %}"
forbidden_ips="192.168.1.14 192.168.1.59 192.168.1.239 10.20.0.114"
for ip in $forbidden_ips; do
  if ip -4 addr show | grep -q " ${ip}/"; then
    echo "REFUSE: ${host} holds forbidden address ${ip}" >&2
    exit 3
  fi
done

if command -v kubeadm >/dev/null 2>&1 && [[ "${BKC_ALLOW_METAL_KUBEADM:-0}" != "1" ]]; then
  echo "REFUSE: kubeadm is present; metal is the virt host, not the kube1 slot." >&2
  exit 4
fi

if systemctl is-active --quiet libvirtd 2>/dev/null; then
  echo "REFUSE: libvirtd is running. Console Virtualization is KubeVirt, not libvirt." >&2
  exit 6
fi

export DEBIAN_FRONTEND=noninteractive

packages="${BKC_OPENSHIFT_PACKAGES:-containerd containernetworking-plugins docker.io docker-cli uidmap iptables iproute2 curl jq ca-certificates kubernetes-client}"
kvm_packages="${BKC_KVM_PACKAGES:-qemu-system-x86 qemu-utils cpu-checker}"

if command -v docker >/dev/null 2>&1; then
  packages="${packages//docker.io/}"
  packages="${packages//docker-cli/}"
  echo "Reusing existing docker at $(command -v docker)"
fi

apt-get update
# shellcheck disable=SC2086
apt-get install -y --no-install-recommends $packages $kvm_packages

install -d -m 0755 /etc/modules-load.d /etc/sysctl.d /var/lib/bkc

cat >/etc/modules-load.d/bkc-openshift-metal.conf <<'EOF'
overlay
br_netfilter
kvm
kvm_intel
EOF

modprobe overlay
modprobe br_netfilter
modprobe kvm || true
modprobe kvm_intel || modprobe kvm_amd || true

cat >/etc/sysctl.d/99-bkc-openshift-metal.conf <<'EOF'
net.bridge.bridge-nf-call-iptables = 1
net.bridge.bridge-nf-call-ip6tables = 1
net.ipv4.ip_forward = 1
EOF
sysctl --system >/dev/null

systemctl enable --now containerd
systemctl enable --now docker

if ! test -c /dev/kvm; then
  echo "FAIL: /dev/kvm missing after kvm module load" >&2
  exit 5
fi

cat >/var/lib/bkc/openshift-metal-prep.json <<EOF
{
  "hostname": "$(hostname -f)",
  "profile": "openshift-metal-cnv-host",
  "cluster_bootstrap": "deferred-to-openshift-provider",
  "vm_ui": "openshift-console-virtualization",
  "virt": "kubevirt-cnv",
  "libvirt": "refused-as-product",
  "next": ["cluster", "cnv-operator", "console-virtualization"],
  "forbidden_ips": "${forbidden_ips}"
}
EOF

echo "metal_host_prep=ok hostname=$(hostname -f) kvm=yes vm_ui=openshift-console-virtualization"
kvm-ok || true
