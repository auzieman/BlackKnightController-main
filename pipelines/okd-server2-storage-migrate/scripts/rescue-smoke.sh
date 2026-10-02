#!/usr/bin/env bash
set -euo pipefail
base=/var/lib/bkc/okd-storage-migration/20260907
cd "$base"
[[ ! -s rescue-smoke.complete ]] || { cat rescue-smoke.complete; exit 0; }
[[ ! -e smoke.pid ]] || { echo 'Prior smoke PID file exists; inspect before retry'; exit 2; }
qemu-system-x86_64 -enable-kvm -cpu host -m 4096 -smp 2 -display none -monitor none -chardev "socket,id=serial0,path=$base/smoke.console,server=on,wait=off,logfile=$base/smoke.serial.log" -serial chardev:serial0 -daemonize -pidfile "$base/smoke.pid" \
 -kernel "$base/media/sysresccd/boot/x86_64/vmlinuz" -initrd "$base/media/sysresccd/boot/x86_64/sysresccd.img" \
 -append 'archisobasedir=sysresccd ip=dhcp archiso_http_srv=http://10.20.0.10/pxe/rescue-systemrescue-13.02/ checksum ar_source=http://10.20.0.10/pxe/rescue-systemrescue-13.02/ ar_suffixes=no ar_nowait copytoram console=ttyS0,115200n8' \
 -netdev user,id=rescuenet,hostfwd=tcp:127.0.0.1:10822-:22 -device virtio-net-pci,netdev=rescuenet
trap 'kill "$(cat "$base/smoke.pid")" 2>/dev/null || true; rm -f "$base/smoke.pid"' EXIT
for attempt in $(seq 1 72); do
 if ssh -i "$base/rescue-key" -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$base/smoke-known_hosts" -p 10822 root@127.0.0.1 'test -s /run/bkc-storage-rescue; uname -r; command -v xfsdump; command -v xfsrestore; command -v rsync; mkfs.xfs -V' >smoke.tools.log 2>/dev/null; then
  cp smoke.tools.log rescue-smoke.complete
  cat rescue-smoke.complete
  exit 0
 fi
 sleep 5
done
tail -30 smoke.serial.log
exit 3
