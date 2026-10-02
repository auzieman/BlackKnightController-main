#!/usr/bin/env bash
# Refuse cluster-identity actions on the AUZiX build host (R730).
# Host-prep packages are allowed. kubeadm/claim/join/root-reset are not.
set -euo pipefail

role="${BKC_OPENSHIFT_ROLE:-}"
allow="${BKC_ALLOW_BUILD_HOST_CLUSTER:-0}"
host="$(hostname -f 2>/dev/null || hostname)"
short="$(hostname -s 2>/dev/null || true)"

is_build_host=0
case "${role}" in
  build-host|r730|r730-ai-01) is_build_host=1 ;;
esac
case "${host}" in
  r730-ai-01|r730-ai-01.*|r730*) is_build_host=1 ;;
esac
case "${short}" in
  r730-ai-01|r730*) is_build_host=1 ;;
esac
if ip -4 addr show 2>/dev/null | grep -q ' 10.20.0.130/'; then
  is_build_host=1
fi

if [[ "${is_build_host}" -eq 1 && "${allow}" != "1" && "${allow}" != "true" ]]; then
  echo "REFUSE: ${host} is the R730 build host. No kubeadm, IP claim, join, or password reset." >&2
  echo "Host-prep only. Server2 wipe is later. Set BKC_ALLOW_BUILD_HOST_CLUSTER=1 only if you mean it." >&2
  exit 2
fi
