#!/usr/bin/env bash
set -euo pipefail

# Build the OKD agent ISO. That ISO is the cluster installer, not a chat step.
dest="${BKC_OKD_DIR:-/var/lib/bkc/okd}"
export PATH="${dest}/bin:${PATH}"
cluster="${dest}/cluster"
iso="${cluster}/agent.x86_64.iso"

if [[ ! -x "${dest}/bin/openshift-install" ]]; then
  echo "REFUSE: run 00-fetch-tools.sh first" >&2
  exit 2
fi
if [[ -s "$iso" && "${BKC_OKD_REBUILD_ISO:-0}" != "1" ]]; then
  echo "okd_agent_iso=exists path=${iso} size=$(stat -c%s "$iso")"
  exit 0
fi
if [[ -f "${cluster}/.openshift_install_state.json" ]]; then
  echo "REFUSE: preserve existing installer state; use artifact recovery or a new cluster directory" >&2
  exit 2
fi
if [[ ! -f "${cluster}/install-config.yaml" || ! -f "${cluster}/agent-config.yaml" ]]; then
  echo "REFUSE: run 10-render-config.sh first" >&2
  exit 2
fi

"${dest}/bin/openshift-install" agent create image --dir "$cluster"
test -s "$iso"
echo "okd_agent_iso=ok path=${iso} size=$(stat -c%s "$iso")"
