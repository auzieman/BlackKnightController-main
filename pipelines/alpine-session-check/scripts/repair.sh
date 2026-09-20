#!/bin/sh
set -eu
apk add dbus-x11 polkit
rc-service lightdm restart
printf '\n=== E SESSION ===\n'
# Login/first-run startup is asynchronous after the display manager starts.
for attempt in $(seq 1 60); do
    if pgrep -x enlightenment; then break; fi
    sleep 1
done
pgrep -x enlightenment
printf '\n=== INSTALLED ASSETS ===\n'
apk info -L alpine-spin-themes alpine-spin-wallpapers
printf '\n=== E STARTUP ===\n'
tail -35 /home/alpine/.e-log.log
