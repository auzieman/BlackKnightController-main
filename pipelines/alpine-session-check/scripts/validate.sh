#!/bin/sh
set -eu
printf '\n=== BOOTED IMAGE ===\n'
cat /etc/alpine-release /etc/alpine-spin/configure.complete
findmnt /
printf '\n=== PUBLIC REPOSITORY ===\n'
cat /etc/apk/repositories
grep -qxF https://auzix.auzietek.com/alpine/repo/v3.24 /etc/apk/repositories
if grep -q '192.168.1.10/netboot' /etc/apk/repositories; then exit 1; fi
apk update
apk info -e eifyd-installer enlightenment terminology sudo firefox libreoffice
printf '\n=== SESSION ===\n'
pidof enlightenment
pidof pipewire
pidof wireplumber
pidof nm-applet
pidof polkitd
rc-service networkmanager status
su alpine -c 'sudo -n true'
printf '\n=== INSTALLER AND ASSETS ===\n'
/usr/libexec/eifyd-install --help
/usr/libexec/eifyd-install inventory
apk info -e e-theme-dark e-theme-transient e-theme-transient-color alpine-spin-wallpapers
find /usr/share/elementary/themes -name '*.edj'
printf '\n=== WORKSTATION APPS ===\n'
flatpak list --system --app --columns=application,version
while IFS= read -r app; do
    flatpak info --system "$app" >/dev/null
done < /etc/alpine-spin/workstation-flatpaks
codex --version
if apk info -e geany >/dev/null 2>&1; then
    printf '\n=== NATIVE PRODUCTIVITY ===\n'
    apk info -e geany galculator mupdf xarchiver
    for app in geany galculator mupdf xarchiver; do command -v "$app"; done
    geany --version
fi
printf '\n=== SPACE ===\n'
df -h /
du -sh /root/.npm /var/cache/apk /var/lib/flatpak/repo/tmp 2>/dev/null || true
printf '\nLIVE IMAGE CHECK COMPLETE\n'
