#!/bin/sh
set -eu
mkdir -p /work/build/out/repository/x86_64
cp /previous/build/out/repository/x86_64/*.apk /work/build/out/repository/x86_64/
cp /previous/build/out/repository/x86_64/APKINDEX.tar.gz /work/build/out/repository/x86_64/
cp /previous/build/out/repository/*.pub /work/build/out/repository/
cp /work/build/out/repository/*.pub /etc/apk/keys/
apk info -v > /work/build/out/build-packages.txt
for file in /work/build/out/repository/x86_64/*.apk; do apk verify "$file"; done
apk --root /work/build/out/validation-root --initdb --keys-dir /etc/apk/keys \
 --repository https://dl-cdn.alpinelinux.org/alpine/v3.24/main \
 --repository https://dl-cdn.alpinelinux.org/alpine/v3.24/community \
 --repository https://auzix.auzietek.com/alpine/repo/v3.24 \
 --repository /work/build/out/repository add --no-scripts ejamz blackknight-wallpapers
test -x /work/build/out/validation-root/usr/bin/ejamz
test -x /work/build/out/validation-root/usr/libexec/ejamz
test -s /work/build/out/validation-root/usr/share/ejamz/player.edj
test -s /work/build/out/validation-root/usr/share/enlightenment/data/backgrounds/BlackKnight-Storm.edj
chroot /work/build/out/validation-root /lib/ld-musl-x86_64.so.1 --list /usr/libexec/ejamz > /work/build/out/runtime-linkage.txt
! grep -q 'Error loading shared library' /work/build/out/runtime-linkage.txt
cp /work/build/out/validation-root/usr/libexec/ejamz /work/build/out/ejamz
cp /work/build/out/validation-root/usr/share/ejamz/player.edj /work/build/out/player.edj
cp /work/build/out/validation-root/usr/share/enlightenment/data/backgrounds/*.edj /work/build/out/
apk --root /work/build/out/validation-root info -v > /work/build/out/runtime-packages.txt
rm -rf /work/build/out/validation-root /work/build/out/apk
cd /work/build/out
find repository -type f -exec sha256sum {} + > SHA256SUMS
echo 'COMPLETE: native APK signatures, clean-root transaction and ELF linkage passed; graphical acceptance remains separate.'
