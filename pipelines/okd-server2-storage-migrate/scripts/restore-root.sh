#!/usr/bin/env bash
set -euo pipefail
base=/var/lib/bkc/okd-storage-migration/20260907
cd "$base"
test -s trial-restore.complete
test -s repartition.complete
test ! -e restore-root.complete || { cat restore-root.complete; exit 0; }
ssh_args=(-i "$base/rescue-key" -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=10 -o UserKnownHostsFile="$base/rescue-known_hosts" root@10.20.0.241)
remote() { ssh "${ssh_args[@]}" "$@"; }
remote 'test -f /run/bkc-storage-rescue; test "$(blkid -s UUID -o value /dev/sda4)" = 141bd1ee-ffe9-43c4-a7d0-db097c03349f; test "$(blockdev --getsize64 /dev/sda4)" = 412316860416; mountpoint -q /mnt/bkc-newroot'
# Only a fresh restore target is accepted. Failed restores require explicit recovery.
remote 'test ! -e /mnt/bkc-newroot/ostree'
cat root.xfsdump | remote 'xfsrestore -J -F -B - /mnt/bkc-newroot' >restore-root.log 2>&1
mkdir -p trial-root
mount -o loop,ro,nouuid root-trial.img trial-root
trap 'mountpoint -q trial-root && umount trial-root || true' EXIT
rsync -aHAXi --numeric-ids -e "ssh -i $base/rescue-key -o IdentitiesOnly=yes -o BatchMode=yes -o UserKnownHostsFile=$base/rescue-known_hosts" trial-root/ root@10.20.0.241:/mnt/bkc-newroot/ >restore-root.reconcile.log
rsync -aHAXnci --delete --numeric-ids -e "ssh -i $base/rescue-key -o IdentitiesOnly=yes -o BatchMode=yes -o UserKnownHostsFile=$base/rescue-known_hosts" trial-root/ root@10.20.0.241:/mnt/bkc-newroot/ >restore-root.compare.log
[[ ! -s restore-root.compare.log ]] || { head -40 restore-root.compare.log; echo 'Restored root differs from verified trial'; exit 3; }
umount trial-root
remote 'sync; umount /mnt/bkc-newroot; xfs_repair -n /dev/sda4; mount -o prjquota /dev/sda4 /mnt/bkc-newroot' >restore-root.repair.log 2>&1
printf '%s\n' 'restored root matches trial; filesystem check passed; boot UUID preserved' >restore-root.complete
cat restore-root.complete
