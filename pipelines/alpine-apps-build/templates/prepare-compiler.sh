#!/bin/sh
set -eu
cp /work/build/alpine-public.rsa.pub /etc/apk/keys/-6aaf02a2.rsa.pub
printf '%s\n' https://dl-cdn.alpinelinux.org/alpine/v3.24/main https://dl-cdn.alpinelinux.org/alpine/v3.24/community https://auzix.auzietek.com/alpine/repo/v3.24 > /etc/apk/repositories
apk add --no-cache alpine-sdk sudo python3 py3-fonttools efl-dev gstreamer-dev
