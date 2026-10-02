#!/usr/bin/env bash
set -euo pipefail

smoke_mode="${BKC_OPENSHIFT_SMOKE_MODE:-false}"

required_commands=(ip sysctl jq containerd docker)
for command_name in "${required_commands[@]}"; do
  command -v "${command_name}" >/dev/null 2>&1 || {
    echo "missing command: ${command_name}" >&2
    exit 1
  }
done

required_packages=(
  containernetworking-plugins
)
if ! command -v docker >/dev/null 2>&1; then
  required_packages+=(containerd docker.io docker-cli)
fi
for package_name in "${required_packages[@]}"; do
  dpkg-query -W -f='${Status}' "${package_name}" 2>/dev/null | grep -q "install ok installed" || {
    echo "missing package: ${package_name}" >&2
    exit 1
  }
done

for module_name in overlay br_netfilter; do
  if ! lsmod | awk '{print $1}' | grep -qx "${module_name}"; then
    if [[ "${smoke_mode}" == "true" ]]; then
      echo "smoke mode: module not currently loaded: ${module_name}"
      continue
    fi
    echo "module not currently loaded: ${module_name}" >&2
    exit 1
  fi
done

if [[ "$(sysctl -n net.ipv4.ip_forward)" != "1" ]]; then
  if [[ "${smoke_mode}" == "true" ]]; then
    echo "smoke mode: net.ipv4.ip_forward is not enabled"
  else
    echo "net.ipv4.ip_forward is not enabled" >&2
    exit 1
  fi
fi

systemctl is-enabled containerd >/dev/null
systemctl is-active containerd >/dev/null
systemctl is-enabled docker >/dev/null
systemctl is-active docker >/dev/null

if [[ ! -f /var/lib/bkc/openshift-host-prep.json ]]; then
  echo "missing BKC OpenShift host-prep marker" >&2
  exit 1
fi

jq -e '.cluster_bootstrap == "deferred-to-openshift-provider"
  or .cluster_bootstrap == "refused-on-build-host"' \
  /var/lib/bkc/openshift-host-prep.json >/dev/null

if [[ "${smoke_mode}" == "true" ]]; then
  jq -e '.smoke_mode == "true"' /var/lib/bkc/openshift-host-prep.json >/dev/null
fi

echo "BKC OpenShift host validation passed."
