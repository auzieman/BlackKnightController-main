#!/usr/bin/env bash
set -euo pipefail

# Fetch pinned OKD client + installer onto the metal. No keyboard.
version="${BKC_OKD_VERSION:-4.22.0-okd-scos.9}"
dest="${BKC_OKD_DIR:-/var/lib/bkc/okd}"
base="https://github.com/okd-project/okd/releases/download/${version}"

install -d -m 0755 "$dest/bin" "$dest/cluster"
cd "$dest"

# Default agent-config uses DHCP (no networkConfig). No nmstatectl.
# Set BKC_OKD_NEED_NMSTATECTL=1 only if you add static NM later.

if [[ ! -x "$dest/bin/oc" ]]; then
  curl -fL --retry 3 -o client.tar.gz "${base}/openshift-client-linux-${version}.tar.gz"
  tar -C "$dest/bin" -xzf client.tar.gz oc kubectl
  rm -f client.tar.gz
fi
if [[ ! -x "$dest/bin/openshift-install" ]]; then
  curl -fL --retry 3 -o install.tar.gz "${base}/openshift-install-linux-${version}.tar.gz"
  tar -C "$dest/bin" -xzf install.tar.gz openshift-install
  rm -f install.tar.gz
fi
chmod 0755 "$dest/bin/oc" "$dest/bin/kubectl" "$dest/bin/openshift-install"
"$dest/bin/openshift-install" version
echo "okd_tools=ok version=${version}"
