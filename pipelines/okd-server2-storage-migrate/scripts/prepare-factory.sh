#!/usr/bin/env bash
set -euo pipefail
base=${BKC_MIGRATION_DIR:-/var/lib/bkc/okd-storage-migration/20260907}
install -d -m 0700 "$base" "$base/receipts"
[[ $(df -B1 --output=avail "$base" | tail -1) -gt 350000000000 ]] || { echo 'Insufficient factory space for backup and trial restore'; exit 2; }
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq xfsdump xfsprogs gdisk rsync squashfs-tools
if [[ ! -s "$base/rescue-key" ]]; then ssh-keygen -q -t ed25519 -N '' -f "$base/rescue-key"; fi
media="$base/media"
install -d -m 0755 "$media"
cd "$media"
iso=systemrescue-13.02-amd64.iso
sha=ad4d670b72859d887c7960142a9a9d36a3e50446694a035e254442f65d6e7572
if [[ ! -s "$iso" ]]; then
 curl -fL --retry 3 https://fastly-cdn.system-rescue.org/releases/13.02/$iso -o "$iso.partial"
 mv "$iso.partial" "$iso"
fi
printf '%s  %s\n' "$sha" "$iso" | sha256sum -c -
if [[ ! -s sysresccd/x86_64/airootfs.sfs ]]; then
 xorriso -osirrox on -indev "$iso" -extract /sysresccd sysresccd
fi
for path in sysresccd/boot/x86_64/vmlinuz sysresccd/boot/x86_64/sysresccd.img sysresccd/x86_64/airootfs.sfs; do test -s "$path"; done
unsquashfs -ll sysresccd/x86_64/airootfs.sfs | grep -E '/(xfsdump|xfsrestore|mkfs.xfs|sshd|sfdisk|sgdisk|rsync)$'
echo 'rescue_media=verified version=13.02 backup_and_trial_space=available'
