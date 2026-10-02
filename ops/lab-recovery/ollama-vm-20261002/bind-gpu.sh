#!/bin/bash
set -euo pipefail
for item in '0000:03:00.0 0x2486' '0000:03:00.1 0x228b'; do
 read -r bdf expected <<< "$item"
 p=/sys/bus/pci/devices/$bdf
 test "$(cat "$p/vendor")" = 0x10de
 test "$(cat "$p/device")" = "$expected"
 test -L "$p/iommu_group"
 for member in "$p"/iommu_group/devices/*; do
  case "${member##*/}" in 0000:03:00.0|0000:03:00.1) ;; *) echo 'GPU group includes another device; refusing binding'; exit 1;; esac
 done
done
modprobe vfio-pci
for bdf in 0000:03:00.0 0000:03:00.1; do
 p=/sys/bus/pci/devices/$bdf
 echo vfio-pci > "$p/driver_override"
 if [ -L "$p/driver" ] && [ "$(basename "$(readlink "$p/driver")")" != vfio-pci ]; then
  echo "$bdf" > "$p/driver/unbind"
 fi
 if [ ! -L "$p/driver" ]; then echo "$bdf" > /sys/bus/pci/drivers_probe; fi
 test "$(basename "$(readlink "$p/driver")")" = vfio-pci
done
