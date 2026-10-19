#!/bin/sh
set -eu
cp /work/build/alpine-public.rsa.pub /etc/apk/keys/-6aaf02a2.rsa.pub
printf '%s\n' https://dl-cdn.alpinelinux.org/alpine/v3.24/main https://dl-cdn.alpinelinux.org/alpine/v3.24/community https://auzix.auzietek.com/alpine/repo/v3.24 > /etc/apk/repositories
apk add --no-cache alpine-sdk sudo python3 efl-dev glib-dev enlightenment py3-gobject3 flatpak
apk update
adduser -D -u 1000 builder
addgroup builder abuild
printf 'builder ALL=(ALL) NOPASSWD: ALL\n' > /etc/sudoers.d/builder
chmod 0755 /work
mkdir -p /work/build/out/apk /home/builder/aports
cp -R /work/aports/. /home/builder/aports/
chown -R builder:builder /home/builder /work/build/out /work/distfiles
# Existing signing identity only: a missing key must fail, not rotate trust.
test -f /home/builder/.abuild/builder-6acd560b.rsa
printf '%s\n' 'f308145bc1a64270e85f58d8af810015a5e2605a5bba1ddbeb2f86da65a42bd4  /home/builder/.abuild/builder-6acd560b.rsa.pub' | sha256sum -c -
cp /home/builder/.abuild/*.pub /etc/apk/keys/
printf 'export REPODEST=/work/build/out/apk\nexport SRCDEST=/work/distfiles\nexport JOBS=2\n' >> /home/builder/.abuild/abuild.conf
for name in enaptic e-control ejamz; do
 su builder -s /bin/sh -c "cd /home/builder/aports/$name && abuild -r"
done
mkdir -p /work/build/out/repository/x86_64
cp /work/previous/x86_64/blackknight-wallpapers-*.apk /work/build/out/repository/x86_64/
cp /work/build/out/apk/aports/x86_64/*.apk /work/build/out/repository/x86_64/
cp /home/builder/.abuild/builder-6acd560b.rsa.pub /work/build/out/repository/
chown -R builder:builder /work/build/out/repository
su builder -s /bin/sh -c 'cd /work/build/out/repository/x86_64 && apk index --rewrite-arch x86_64 -o APKINDEX.tar.gz *.apk && abuild-sign APKINDEX.tar.gz'
for file in /work/build/out/repository/x86_64/*.apk; do apk verify "$file"; done
apk --root /work/build/out/validation-root --initdb --keys-dir /etc/apk/keys \
 --repository https://dl-cdn.alpinelinux.org/alpine/v3.24/main \
 --repository https://dl-cdn.alpinelinux.org/alpine/v3.24/community \
 --repository https://auzix.auzietek.com/alpine/repo/v3.24 \
 --repository /work/build/out/repository add --no-scripts enaptic e-control ejamz blackknight-wallpapers
root=/work/build/out/validation-root
for exe in /usr/libexec/enaptic/enaptic /usr/libexec/enaptic/enaptic-transaction /usr/libexec/e-control/workstation-settings; do
 test -x "$root$exe"
 chroot "$root" /lib/ld-musl-x86_64.so.1 --list "$exe" >> /work/build/out/runtime-linkage.txt
done
! grep -q 'Error loading shared library' /work/build/out/runtime-linkage.txt
for app in enaptic e-control; do test -x "$root/usr/bin/$app";test -f "$root/usr/share/applications/$app.desktop";done
test -f "$root/usr/lib/enlightenment/modules/workstation_settings/linux-gnu-x86_64-0.27.1/module.so"
test -x "$root/usr/libexec/enaptic/enaptic-helper"
test -x "$root/usr/libexec/workstation-settings/settings-helper"
for exe in /usr/sbin/usermod /usr/sbin/useradd /usr/sbin/chpasswd /usr/bin/gdbus /usr/bin/pkexec; do test -x "$root$exe"; done
test -f "$root/usr/share/polkit-1/actions/org.auzietek.enaptic.policy"
test -f "$root/usr/share/polkit-1/actions/org.auzietek.workstation-settings.policy"
chroot "$root" python3 -c 'import sys;sys.path.insert(0,"/usr/libexec/enaptic");import apk_backend,flatpak_transactions;flatpak_transactions.libraries();sys.path.insert(0,"/usr/libexec/e-control");import settings_core;import dbus;print("PASS installed provider imports and Flatpak introspection")'
apk --root "$root" info -v > /work/build/out/runtime-packages.txt
apk info -v > /work/build/out/build-packages.txt
rm -rf "$root" /work/build/out/apk
cd /work/build/out
find repository -type f -exec sha256sum {} + > SHA256SUMS
echo 'COMPLETE: signed packages, clean-root installation, providers, launchers and native linkage verified.'
