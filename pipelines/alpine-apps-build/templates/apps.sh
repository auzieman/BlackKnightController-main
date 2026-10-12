#!/bin/sh
set -eu
cp /work/build/alpine-public.rsa.pub /etc/apk/keys/-6aaf02a2.rsa.pub
printf '%s\n' https://dl-cdn.alpinelinux.org/alpine/v3.24/main https://dl-cdn.alpinelinux.org/alpine/v3.24/community https://auzix.auzietek.com/alpine/repo/v3.24 > /etc/apk/repositories
apk add --no-cache alpine-sdk sudo python3 py3-fonttools efl-dev gstreamer-dev
apk update
adduser -D -u 1000 builder
addgroup builder abuild
printf 'builder ALL=(ALL) NOPASSWD: ALL\n' > /etc/sudoers.d/builder
chmod 0755 /work
mkdir -p /work/build/out/apk /home/builder/aports
cp -R /work/aports/. /home/builder/aports/
chown -R builder:builder /home/builder /work/build/out /work/distfiles
if ! ls /home/builder/.abuild/*.rsa >/dev/null 2>&1; then
 su builder -s /bin/sh -c 'abuild-keygen -a -i -n'
fi
cp /home/builder/.abuild/*.pub /etc/apk/keys/
printf 'export REPODEST=/work/build/out/apk\nexport SRCDEST=/work/distfiles\nexport JOBS=2\n' >> /home/builder/.abuild/abuild.conf
for name in ejamz blackknight-wallpapers; do
 su builder -s /bin/sh -c "cd /home/builder/aports/$name && abuild -r"
done
mkdir -p /work/build/out/repository/x86_64
cp /work/build/out/apk/aports/x86_64/*.apk /work/build/out/repository/x86_64/
cp /work/build/out/apk/aports/x86_64/APKINDEX.tar.gz /work/build/out/repository/x86_64/
cp /home/builder/.abuild/*.pub /work/build/out/repository/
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
