#!/usr/bin/env bash
set -euo pipefail
# Reuse the ISO's cluster identity and embedded agent configuration.
dest="${BKC_OKD_DIR:-/var/lib/bkc/okd}"
export PATH="${dest}/bin:${PATH}"
cluster="${dest}/cluster"
base="${BKC_OKD_PXE_URL:-http://10.20.0.10/pxe/okd}"
test -s "$cluster/.openshift_install_state.json"
# The installer persists TmpPath in AgentArtifacts, then removes that directory.
# Restore only the base PXE files from its recorded ISO; keep cluster state intact.
mapfile -t cached < <(python3 - "$cluster/.openshift_install_state.json" <<'PYCODE'
import json, sys
asset = json.load(open(sys.argv[1]))["*image.AgentArtifacts"]
print(asset["TmpPath"])
print(asset["ISOPath"])
PYCODE
)
[[ "${cached[0]}" == /tmp/agent* && -s "${cached[1]}" ]]
install -d "${cached[0]}"
xorriso -osirrox on -indev "${cached[1]}" -extract / "${cached[0]}"
# Use the base image's complete kernel arguments, just as AgentPXEFiles does.
kargs="$(python3 - "${cached[0]}/coreos/kargs.json" <<'PYCODE'
import json, re, sys
print(re.sub(r"coreos\.liveiso=[^ ]+ ?", "", json.load(open(sys.argv[1]))["default"]))
PYCODE
)"
openshift-install agent create pxe-files --dir "$cluster"
cd "$cluster/boot-artifacts"
for asset in agent.x86_64-vmlinuz agent.x86_64-initrd.img agent.x86_64-rootfs.img; do
  test -s "$asset"
done
cat >agent.x86_64.ipxe <<EOF
#!ipxe
initrd --name initrd ${base}/agent.x86_64-initrd.img
kernel ${base}/agent.x86_64-vmlinuz initrd=initrd coreos.live.rootfs_url=${base}/agent.x86_64-rootfs.img ${kargs}
boot
EOF
chmod 0644 agent.x86_64-* agent.x86_64.ipxe
sha256sum agent.x86_64-* agent.x86_64.ipxe >SHA256SUMS
echo "okd_pxe_assets=ready cluster_identity=preserved"
cat SHA256SUMS
