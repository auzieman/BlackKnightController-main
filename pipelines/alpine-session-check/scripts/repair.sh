#!/bin/sh
set -eu
apk add networkmanager-cli
# Same native E startup selection as AlpinE image/gen-skeleton.py.
install -d -o alpine -g alpine /home/alpine/.e/e/applications/startup
printf '%s\n' /etc/xdg/autostart/pipewire.desktop /etc/xdg/autostart/nm-applet.desktop /etc/xdg/autostart/blueman.desktop /etc/xdg/autostart/polkit-gnome-authentication-agent-1.desktop > /home/alpine/.e/e/applications/startup/.order
chown alpine:alpine /home/alpine/.e/e/applications/startup/.order
rc-service lightdm restart
printf '\n=== E SESSION ===\n'
# Login/first-run startup is asynchronous after the display manager starts.
for attempt in $(seq 1 60); do
    if pgrep -x enlightenment; then break; fi
    sleep 1
done
pgrep -x enlightenment
for attempt in $(seq 1 60); do
    if pgrep -x wireplumber && pgrep -x nm-applet; then break; fi
    sleep 1
done
pgrep -x pipewire
pgrep -x wireplumber
pgrep -x nm-applet
nmcli general status
printf '\n=== INSTALLED ASSETS ===\n'
apk info -L alpine-spin-themes alpine-spin-wallpapers
printf '\n=== E STARTUP ===\n'
tail -35 /home/alpine/.e-log.log
