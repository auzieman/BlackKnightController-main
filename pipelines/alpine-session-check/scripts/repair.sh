#!/bin/sh
set -eu
# Match image/gen-skeleton.py: E's standard profile supplies its polkit agent.
for order in /home/alpine/.e/e/applications/startup/.order /etc/skel/.e/e/applications/startup/.order; do
    if [ -f "$order" ]; then
        sed -i '\|^/etc/xdg/autostart/polkit-gnome-authentication-agent-1.desktop$|d' "$order"
    fi
done
if apk info -e polkit-gnome >/dev/null; then apk del polkit-gnome; fi
monitor_pid=
if command -v dbus-monitor >/dev/null; then
    dbus-monitor --system "interface='org.freedesktop.PolicyKit1.Authority',member='RegisterAuthenticationAgent'" > /tmp/eifyd-policy-registration.log 2>&1 &
    monitor_pid=$!
    trap '[ -z "$monitor_pid" ] || kill "$monitor_pid" 2>/dev/null || true' EXIT
fi
rc-service lightdm restart
printf '\n=== E SESSION ===\n'
# Login/first-run startup is asynchronous after the display manager starts.
for attempt in $(seq 1 60); do
    if pidof enlightenment; then break; fi
    sleep 1
done
pidof enlightenment
for attempt in $(seq 1 60); do
    if pidof wireplumber && pidof nm-applet; then break; fi
    sleep 1
done
pidof pipewire
pidof wireplumber
pidof nm-applet
nmcli general status
printf '\n=== INSTALLED ASSETS ===\n'
apk info -e e-theme-dark e-theme-transient e-theme-transient-color alpine-spin-wallpapers
printf '\n=== E STARTUP ===\n'
tail -35 /home/alpine/.e-log.log
if [ -n "$monitor_pid" ]; then cat /tmp/eifyd-policy-registration.log; fi
