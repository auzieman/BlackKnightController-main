#!/usr/bin/env bash
set -euo pipefail
# Run from the factory, which owns the installer state and kubeconfig.
dest="${BKC_OKD_DIR:-/var/lib/bkc/okd}"
export PATH="${dest}/bin:${PATH}"
export KUBECONFIG="${dest}/cluster/auth/kubeconfig"
lease="${BKC_OKD_RENDEZVOUS_IP:-10.20.0.241}"
name="${BKC_OKD_CLUSTER_NAME:-openshift01}"
domain="${BKC_OKD_BASE_DOMAIN:-morgans.lan}"
test -s "$KUBECONFIG"
# House DHCP on the factory uses the router's resolver; pin just this cluster.
python3 - "$lease" "$name" "$domain" <<'PY'
from pathlib import Path
import sys
ip,name,domain=sys.argv[1:]
p=Path('/etc/hosts')
lines=[l for l in p.read_text().splitlines() if not l.endswith('# bkc-server2-okd')]
lines.append(f'{ip} api.{name}.{domain} api-int.{name}.{domain} console-openshift-console.apps.{name}.{domain} oauth-openshift.apps.{name}.{domain} # bkc-server2-okd')
p.write_text('\n'.join(lines)+'\n')
PY
# Preserve exit status through redaction; never place kubeadmin passwords in BKC logs.
openshift-install agent wait-for bootstrap-complete --dir "${dest}/cluster" --log-level=info 2>&1 | sed '/password:/I s/.*/Cluster credentials remain in the factory auth directory./'
openshift-install agent wait-for install-complete --dir "${dest}/cluster" --log-level=info 2>&1 | sed '/password:/I s/.*/Cluster credentials remain in the factory auth directory./'
oc get nodes -o wide
oc get clusteroperators
oc get clusterversion
echo "okd_install=complete"
