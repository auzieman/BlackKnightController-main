#!/bin/sh
set -eu
fail() {
 printf '\nINSTALL STOPPED: %s\nLogs: /tmp/bkc-perc and /var/log/syslog\nDiagnostic shell below. Exit returns a failure to the installer.\n' "$*" >/dev/tty2
 chvt 2 || true
 /bin/sh </dev/tty2 >/dev/tty2 2>&1
 exit 1
}
grep -qi '^20:04:0f:e9:70:40$' /sys/class/net/*/address || fail 'Wrong MAC'
[ "$(cat /sys/class/dmi/id/product_name)" = 'PowerEdge R630' ] || fail 'Wrong chassis model'
mem=$(awk '/MemTotal/ {print $2}' /proc/meminfo)
[ "$mem" -ge 12000000 ] && [ "$mem" -le 20000000 ] || fail 'Expected the reduced 16 GB R630'
disks=$(list-devices disk)
set -- $disks
[ "$#" -eq 1 ] || fail 'Expected exactly one Linux-visible disk; check PERC configuration'
disk=$1
case "$disk" in /dev/sd[a-z]) ;; *) fail 'Unexpected disk type';; esac
name=${disk#/dev/}
[ "$(cat /sys/class/block/$name/removable)" = 0 ] || fail 'Refusing removable disk'
case "$(readlink -f /sys/class/block/$name/device)" in *usb*) fail 'Refusing USB disk';; esac
[ "$(cat /sys/class/block/$name/size)" -gt 1000000000 ] || fail 'Unexpected disk capacity'
[ "$(cat /sys/class/block/$name/queue/rotational)" = 1 ] || fail 'This overwrite profile is for the expected HDD only'
[ "$(cat /sys/class/block/$name/ro)" = 0 ] || fail 'Disk is read-only'
if grep -q "^$disk" /proc/mounts; then fail 'Target has mounted filesystems'; fi
sectors=$(cat /sys/class/block/$name/size)
if [ ! -f /tmp/bkc-resale-wipe.complete ]; then
 echo "Overwriting ALL $sectors addressable sectors on $disk. This can take several hours. Do not interrupt power." >/dev/console
 full=$((sectors / 2048)); remainder=$((sectors % 2048))
 dd if=/dev/zero of="$disk" bs=1048576 count="$full" || fail 'Full-disk overwrite failed'
 if [ "$remainder" -ne 0 ]; then
  dd if=/dev/zero of="$disk" bs=512 seek=$((full * 2048)) count="$remainder" || fail 'Final-sector overwrite failed'
 fi
 sync
 dd if=/dev/zero of=/tmp/bkc-zero-sample bs=1048576 count=1 || fail 'Cannot prepare verification sample'
 i=0
 while [ "$i" -le 16 ]; do
  offset=$(((sectors - 2048) * i / 16))
  dd if="$disk" of=/tmp/bkc-read-sample bs=512 skip="$offset" count=2048 || fail 'Disk verification read failed'
  cmp /tmp/bkc-zero-sample /tmp/bkc-read-sample || fail 'Overwrite sample did not verify'
  i=$((i + 1))
 done
 printf 'MAC 20:04:0f:e9:70:40\nTarget %s\nSectors %s\nOne complete logical-sector zero overwrite; 17 distributed 1 MiB samples verified.\nNot a firmware sanitize operation; inaccessible/remapped sectors are outside this check.\n' "$disk" "$sectors" > /tmp/bkc-resale-wipe.complete
 echo 'Full overwrite complete and samples verified. Starting Debian partitioning.' >/dev/console
fi
. /usr/share/debconf/confmodule
db_set partman-auto/disk "$disk"
db_set grub-installer/bootdev "$disk"
printf '%s\n' "$disk" > /tmp/bkc-install-target
echo "Verified R630 70:40, 16 GB, sole disk $disk; repartition/install authorized by boot-menu selection." >/dev/console
