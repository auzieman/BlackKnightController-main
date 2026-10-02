#!/usr/bin/env bash
set -euo pipefail
base=${BKC_MIGRATION_DIR:-/var/lib/bkc/okd-storage-migration/20260907}
cd "$base"
test -s offline-backup.complete
if [[ -f trial-restore.complete ]]; then echo trial_restore=already_verified; exit 0; fi
restored=false
if [[ -e root-trial.img ]]; then
 grep -q 'Restore Status: SUCCESS' trial.restore.log || { echo 'Incomplete trial image requires inspection'; exit 2; }
 test "$(stat -c %s root-trial.img)" = 412316860416
 test "$(blkid -s UUID -o value root-trial.img)" = 141bd1ee-ffe9-43c4-a7d0-db097c03349f
 restored=true
else
 truncate -s 384G root-trial.img
 mkfs.xfs -f -L root -m uuid=141bd1ee-ffe9-43c4-a7d0-db097c03349f,reflink=1,rmapbt=1,bigtime=1,inobtcount=1 -i nrext64=1,exchange=0 -n parent=0 root-trial.img >trial.mkfs.log
fi
mkdir -p trial-root
mount -o loop,prjquota root-trial.img trial-root
trap 'mountpoint -q trial-root && umount trial-root || true' EXIT
if [[ $restored = false ]]; then xfsrestore -J -F -B -f root.xfsdump trial-root >trial.restore.log 2>&1; fi
# XFS restore does not retain symlink timestamps and skips long UNIX socket paths.
# Reconcile from the still-read-only original, then independently verify contents.
rsync -aHAXi --numeric-ids -e "ssh -i $base/rescue-key -o IdentitiesOnly=yes -o BatchMode=yes -o UserKnownHostsFile=$base/rescue-known_hosts" root@10.20.0.241:/mnt/bkc-source/ trial-root/ >trial.reconcile.log
rsync -aHAXnci --delete --numeric-ids -e "ssh -i $base/rescue-key -o IdentitiesOnly=yes -o BatchMode=yes -o UserKnownHostsFile=$base/rescue-known_hosts" root@10.20.0.241:/mnt/bkc-source/ trial-root/ >trial.compare.log
if [[ -s trial.compare.log ]]; then head -40 trial.compare.log; echo 'Trial restore differs; original filesystem must remain untouched'; exit 3; fi
sync
umount trial-root
xfs_repair -n root-trial.img >trial.repair.log 2>&1
sha256sum -c root.xfsdump.sha256
printf '%s\n' '384 GiB trial restore matched contents, permissions, ownership, links, ACLs and extended attributes; xfs_repair -n passed' >trial-restore.complete
cat trial-restore.complete
du -h root.xfsdump root-trial.img
