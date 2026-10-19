#!/bin/sh
set -eu
wget -q -O /etc/apk/keys/-6aaf02a2.rsa.pub https://auzix.auzietek.com/alpine/repo/v3.24/-6aaf02a2.rsa.pub
printf '%s\n' '764a27cd8e1b79cca97abd0c7b110ecb1b3acf62b14aa801656e9db216e9ef6e  /etc/apk/keys/-6aaf02a2.rsa.pub' | sha256sum -c -
wget -q -O /etc/apk/keys/builder-6acd560b.rsa.pub https://auzix.auzietek.com/alpine/repo/apps/v3.24/builder-6acd560b.rsa.pub
printf '%s\n' 'f308145bc1a64270e85f58d8af810015a5e2605a5bba1ddbeb2f86da65a42bd4  /etc/apk/keys/builder-6acd560b.rsa.pub' | sha256sum -c -
printf '%s\n' https://dl-cdn.alpinelinux.org/alpine/v3.24/main https://dl-cdn.alpinelinux.org/alpine/v3.24/community https://auzix.auzietek.com/alpine/repo/v3.24 https://auzix.auzietek.com/alpine/repo/apps/v3.24 > /etc/apk/repositories
apk update
apk add --simulate enaptic e-control ejamz blackknight-wallpapers
echo 'COMPLETE: published signed indexes trusted and companion packages resolve with native APK.'
