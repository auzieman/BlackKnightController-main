#!/usr/bin/env bash
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "This script must run as root." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive

# cri-tools is not in Trixie; leave it optional. kubernetes-client is kubectl.
# docker-cli is required: docker.io without recommends does not ship `docker`.
role="${BKC_OPENSHIFT_ROLE:-}"
packages="${BKC_OPENSHIFT_PACKAGES:-containerd containernetworking-plugins docker.io docker-cli uidmap iptables iproute2 curl jq ca-certificates kubernetes-client}"
optional_packages="${BKC_OPENSHIFT_OPTIONAL_PACKAGES:-}"
enable_swapoff="${BKC_OPENSHIFT_SWAPOFF:-true}"
enable_oc_clients="${BKC_ENABLE_OC_CLIENTS:-false}"
smoke_mode="${BKC_OPENSHIFT_SMOKE_MODE:-false}"
reuse_docker="${BKC_REUSE_EXISTING_DOCKER:-true}"

is_build_host=0
case "${role}" in
  build-host|r730|r730-ai-01) is_build_host=1 ;;
esac
if hostname | grep -Eq '^r730'; then
  is_build_host=1
fi
if ip -4 addr show 2>/dev/null | grep -q ' 10.20.0.130/'; then
  is_build_host=1
fi
if [[ "${is_build_host}" -eq 1 ]]; then
  enable_swapoff=false
  role=build-host
fi

if [[ "${reuse_docker}" == "true" ]] && command -v docker >/dev/null 2>&1; then
  packages="${packages//docker.io/}"
  packages="${packages//docker-cli/}"
  echo "Reusing existing docker at $(command -v docker); not installing Debian docker.io."
fi

apt-get update
# shellcheck disable=SC2086
apt-get install -y --no-install-recommends $packages

if [[ -n "${optional_packages}" ]]; then
  # shellcheck disable=SC2086
  apt-get install -y --no-install-recommends $optional_packages || {
    if [[ "${smoke_mode}" == "true" ]]; then
      echo "smoke mode: optional packages not installed: ${optional_packages}"
    else
      echo "optional packages failed: ${optional_packages}" >&2
      exit 1
    fi
  }
fi

install -d -m 0755 /etc/modules-load.d /etc/sysctl.d /etc/containerd /var/lib/bkc

cat >/etc/modules-load.d/bkc-openshift-host.conf <<'EOF'
overlay
br_netfilter
EOF

if [[ "${smoke_mode}" == "true" ]]; then
  modprobe overlay || echo "smoke mode: overlay module unavailable"
  modprobe br_netfilter || echo "smoke mode: br_netfilter module unavailable"
else
  modprobe overlay
  modprobe br_netfilter
fi

cat >/etc/sysctl.d/99-bkc-openshift-host.conf <<'EOF'
net.bridge.bridge-nf-call-iptables = 1
net.bridge.bridge-nf-call-ip6tables = 1
net.ipv4.ip_forward = 1
EOF
sysctl --system >/dev/null

if [[ "${enable_swapoff}" == "true" ]]; then
  swapoff -a || true
  if [[ -f /etc/fstab ]]; then
    sed -i.bak-bkc-openshift 's/^\([^#].*[ \t]swap[ \t].*\)$/# bkc-openshift \1/' /etc/fstab || true
  fi
fi

if [[ "${is_build_host}" -eq 1 ]] && systemctl is-active --quiet docker; then
  echo "Build host: leaving running docker/containerd alone."
  systemctl is-active --quiet containerd && systemctl enable containerd || true
  systemctl enable docker || true
else
  systemctl enable --now containerd
  systemctl enable --now docker
fi

if [[ "${enable_oc_clients}" == "true" ]]; then
  echo "oc/openshift-install fetch is a later provider; not downloading tonight."
fi

bootstrap="deferred-to-openshift-provider"
if [[ "${is_build_host}" -eq 1 ]]; then
  bootstrap="refused-on-build-host"
fi
cat >/var/lib/bkc/openshift-host-prep.json <<EOF
{
  "smoke_mode": "${smoke_mode}",
  "swapoff": "${enable_swapoff}",
  "oc_clients": "${enable_oc_clients}",
  "cluster_role": "${role:-host-prep}",
  "cluster_bootstrap": "${bootstrap}",
  "capabilities": ["containerd", "docker-swarm", "cni", "kubectl-if-present"]
}
EOF

echo "BKC OpenShift host preparation complete."
