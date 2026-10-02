#!/usr/bin/env bash
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "This script must run as root." >&2
  exit 1
fi
here="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=refuse-if-build-host.sh
. "${here}/refuse-if-build-host.sh"

export DEBIAN_FRONTEND=noninteractive
node_name="${BKC_K8S_NODE_NAME:?set BKC_K8S_NODE_NAME to kube2.lab.auzietek.com or kube3.lab.auzietek.com}"
lan_if="${BKC_KUBE_LAN_IF:-ens19}"
node_ip="${BKC_K8S_NODE_IP:?set BKC_K8S_NODE_IP}"
prefix="${BKC_KUBE_LAN_PREFIX:-24}"
k8s_minor="${BKC_K8S_MINOR:-v1.32}"
join_cmd="${BKC_K8S_JOIN_CMD:?set BKC_K8S_JOIN_CMD from kubeadm token create --print-join-command}"

ip link set "${lan_if}" up
ip addr replace "${node_ip}/${prefix}" dev "${lan_if}"
if ! grep -q "iface ${lan_if} inet static" /etc/network/interfaces; then
  cat >>/etc/network/interfaces <<EOF

auto ${lan_if}
iface ${lan_if} inet static
	address ${node_ip}/${prefix}
EOF
fi

short_name="${node_name%%.*}"
hostnamectl set-hostname "${node_name}"
if ! grep -qE "[[:space:]]${node_name}([[:space:]]|$)" /etc/hosts; then
  printf '%s\t%s %s\n' "${node_ip}" "${node_name}" "${short_name}" >>/etc/hosts
fi
if ! grep -q 'kube1.lab.auzietek.com' /etc/hosts; then
  printf '192.168.1.14\tkube1.lab.auzietek.com kube1\n' >>/etc/hosts
fi

apt-get update
apt-get install -y --no-install-recommends gnupg curl ca-certificates apt-transport-https
if [[ ! -f /etc/apt/keyrings/kubernetes-apt-keyring.gpg ]]; then
  curl -fsSL "https://pkgs.k8s.io/core:/stable:/${k8s_minor}/deb/Release.key" \
    | gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg
fi
printf 'deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/%s/deb/ /\n' \
  "${k8s_minor}" >/etc/apt/sources.list.d/kubernetes.list
apt-get update
apt-get install -y --no-install-recommends kubelet kubeadm cri-tools
apt-mark hold kubelet kubeadm >/dev/null

if ! grep -q 'SystemdCgroup = true' /etc/containerd/config.toml 2>/dev/null; then
  containerd config default >/etc/containerd/config.toml
  sed -i 's/SystemdCgroup = false/SystemdCgroup = true/' /etc/containerd/config.toml
fi
if grep -q 'bin_dir = "/usr/lib/cni"' /etc/containerd/config.toml; then
  sed -i 's|bin_dir = "/usr/lib/cni"|bin_dir = "/opt/cni/bin"|' /etc/containerd/config.toml
fi
systemctl restart containerd
systemctl enable --now containerd kubelet
install -d -m 0755 /usr/lib/cni /opt/cni/bin
if [[ -x /opt/cni/bin/flannel ]]; then
  ln -sfn /opt/cni/bin/flannel /usr/lib/cni/flannel
fi

if [[ ! -f /var/lib/kubelet/config.yaml ]]; then
  # shellcheck disable=SC2086
  ${join_cmd} --cri-socket unix:///run/containerd/containerd.sock --node-name "${node_name}"
fi

install -d -m 0755 /var/lib/bkc
cat >/var/lib/bkc/k8s-worker.json <<EOF
{
  "role": "worker",
  "node": "${node_name}",
  "ip": "${node_ip}",
  "lead": "kube1.lab.auzietek.com",
  "control_plane_mix": false
}
EOF

echo "BKC worker ${node_name} joined."
