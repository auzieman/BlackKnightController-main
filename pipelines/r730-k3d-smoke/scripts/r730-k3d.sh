#!/usr/bin/env bash
set -euo pipefail

# Runs on r730-ai-01. k3d only. No kubeadm, no swapoff, no kube1 IPs.

action="${1:-status}"
cluster="${K3D_CLUSTER_NAME:-r730-smoke}"
api_port="${K3D_API_PORT:-16443}"
k3d_version="${K3D_VERSION:-v5.8.3}"
min_free_kb=$((8 * 1024 * 1024))

need_cmd() {
  command -v "$1" >/dev/null 2>&1
}

free_kb() {
  df -Pk / | awk 'NR==2 {print $4}'
}

status() {
  echo "host: $(hostname) $(uname -r)"
  echo "uptime: $(uptime)"
  echo "memory:"
  free -h | sed 's/^/  /'
  echo "disk /:"
  df -h / | sed 's/^/  /'
  echo "free_kb: $(free_kb)"
  echo
  echo "guards:"
  printf '  docker: %s\n' "$(need_cmd docker && echo ok || echo missing)"
  printf '  kubeadm: %s\n' "$(need_cmd kubeadm && echo PRESENT-refuse-create || echo absent)"
  printf '  virsh: %s\n' "$(need_cmd virsh && echo ok || echo absent)"
  printf '  ollama: %s\n' "$(ss -lnt | awk '$4 ~ /:11434$/ {found=1} END {print found ? "listen :11434" : "down"}')"
  echo
  echo "docker containers (leave these):"
  docker ps --format '  {{.Names}} {{.Status}}' || true
  echo
  if need_cmd k3d; then
    echo "k3d: $(k3d version | tr '\n' ' ')"
    echo "clusters:"
    k3d cluster list || true
    if k3d cluster list -o json 2>/dev/null | grep -q "\"name\":\"${cluster}\""; then
      echo
      echo "kubectl nodes (cluster ${cluster}):"
      k3d kubeconfig get "$cluster" >/tmp/r730-k3d.kubeconfig 2>/dev/null || true
      if [[ -s /tmp/r730-k3d.kubeconfig ]] && need_cmd kubectl; then
        kubectl --kubeconfig /tmp/r730-k3d.kubeconfig get nodes -o wide || true
        kubectl --kubeconfig /tmp/r730-k3d.kubeconfig get pods -A || true
      fi
    fi
  else
    echo "k3d: not installed"
  fi
}

install_k3d() {
  if need_cmd k3d; then
    return
  fi
  echo "installing k3d ${k3d_version}"
  curl -fsSL "https://github.com/k3d-io/k3d/releases/download/${k3d_version}/k3d-linux-amd64" -o /usr/local/bin/k3d
  chmod +x /usr/local/bin/k3d
  k3d version
}

create() {
  if need_cmd kubeadm; then
    echo "refuse: kubeadm is on this host; will not add a second control plane here" >&2
    exit 2
  fi
  avail="$(free_kb)"
  if (( avail < min_free_kb )); then
    echo "refuse: only ${avail} KB free on /, need ${min_free_kb} KB" >&2
    df -h / >&2
    exit 2
  fi
  docker info >/dev/null
  install_k3d
  if k3d cluster list -o json 2>/dev/null | grep -q "\"name\":\"${cluster}\""; then
    echo "cluster ${cluster} already exists"
    status
    return
  fi
  k3d cluster create "$cluster" \
    --servers 1 \
    --agents 0 \
    --api-port "127.0.0.1:${api_port}" \
    --kubeconfig-update-default=false \
    --wait
  status
}

destroy() {
  if ! need_cmd k3d; then
    echo "k3d not installed; nothing to destroy"
    return
  fi
  if k3d cluster list -o json 2>/dev/null | grep -q "\"name\":\"${cluster}\""; then
    k3d cluster delete "$cluster"
  else
    echo "cluster ${cluster} not present"
  fi
  status
}

case "$action" in
  status) status ;;
  create) create ;;
  destroy) destroy ;;
  *)
    echo "unknown action: $action" >&2
    exit 2
    ;;
esac
