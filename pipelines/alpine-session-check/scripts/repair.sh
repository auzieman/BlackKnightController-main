#!/bin/sh
set -eu
apk add dbus-x11 polkit
rc-service lightdm restart
sleep 12
printf '\n=== E SESSION ===\n'
pgrep -x enlightenment
printf '\n=== INSTALLED ASSETS ===\n'
apk info -L alpine-spin-themes alpine-spin-wallpapers
printf '\n=== E STARTUP ===\n'
tail -35 /home/alpine/.e-log.log
