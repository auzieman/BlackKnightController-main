#!/bin/sh
set -eu
chmod 0755 /work
cp /work/build/alpine-public.rsa.pub /etc/apk/keys/-6aaf02a2.rsa.pub
printf '%s\n' https://dl-cdn.alpinelinux.org/alpine/v3.24/main https://dl-cdn.alpinelinux.org/alpine/v3.24/community https://auzix.auzietek.com/alpine/repo/v3.24 > /etc/apk/repositories
apk update
adduser -D -u 1000 builder
addgroup builder abuild
mkdir -p /work/build/out/repository/x86_64
cp /previous/build/out/repository/x86_64/*.apk /work/build/out/repository/x86_64/
printf '%s\n' 'f308145bc1a64270e85f58d8af810015a5e2605a5bba1ddbeb2f86da65a42bd4  /home/builder/.abuild/builder-6acd560b.rsa.pub' | sha256sum -c -
cp /home/builder/.abuild/builder-6acd560b.rsa.pub /etc/apk/keys/
cp /home/builder/.abuild/builder-6acd560b.rsa.pub /work/build/out/repository/
chown -R builder:builder /work/build/out /home/builder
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
