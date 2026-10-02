#!/usr/bin/env bash
set -euo pipefail
base=${BKC_MIGRATION_DIR:-/var/lib/bkc/okd-storage-migration/20260907}
cd "$base"
ssh_args=(-i "$base/rescue-key" -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$base/rescue-known_hosts" root@10.20.0.241)
remote() { ssh "${ssh_args[@]}" "$@"; }
remote "test -f /run/bkc-storage-rescue; test \"\$(lsblk -dn -o WWN /dev/sda)\" = 0x61866da0b843f60008b71b7b029d853f; test \"\$(blkid -s UUID -o value /dev/sda4)\" = 141bd1ee-ffe9-43c4-a7d0-db097c03349f; test \"\$(blockdev --getsize64 /dev/sda4)\" -gt 3000000000000"
if [[ -f offline-backup.complete ]]; then
 sha256sum -c root.xfsdump.sha256
 echo offline_backup=already_verified
 exit 0
fi
remote 'set -eu; if findmnt -rn -S /dev/sda4 >/dev/null; then test "$(findmnt -rn -S /dev/sda4 -o TARGET)" = /mnt/bkc-source; else mkdir -p /mnt/bkc-source; mount -o ro /dev/sda4 /mnt/bkc-source; fi; findmnt -no OPTIONS /mnt/bkc-source | grep -w ro'
remote 'sfdisk --dump /dev/sda' >partition-table.before
remote 'lsblk -J -o NAME,SIZE,TYPE,FSTYPE,UUID,PARTUUID,WWN' >devices.before.json
remote 'sgdisk --backup=/run/bkc-gpt.bin /dev/sda >/dev/null; cat /run/bkc-gpt.bin' >gpt.before.bin
remote 'dd if=/dev/sda bs=1M count=4 status=none' >boot-prefix.before.bin
remote 'dd if=/dev/sda2 bs=4M status=none' >efi.before.img
remote 'dd if=/dev/sda3 bs=4M status=none' >boot.before.img
# The filesystem is offline and read-only for the entire dump and trial restore.
remote 'xfsdump -J -F -l 0 -p 60 -L bkc-server2-root -M bkc-server2-root - /mnt/bkc-source' >root.xfsdump.partial 2>root.xfsdump.log
mv root.xfsdump.partial root.xfsdump
sha256sum root.xfsdump >root.xfsdump.sha256
sha256sum gpt.before.bin boot-prefix.before.bin efi.before.img boot.before.img >boot.sha256
sync
printf '%s\n' 'offline root dump and boot metadata complete' >offline-backup.complete
ls -lh root.xfsdump boot.before.img
cat root.xfsdump.sha256
tail -6 root.xfsdump.log
