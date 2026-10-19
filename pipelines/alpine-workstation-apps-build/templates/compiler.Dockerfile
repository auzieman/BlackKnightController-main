FROM alpine:3.24.2@sha256:d56c381f961d307a21b3ca004cf1e3910f106644aefb1f43e654c8a56c4fd395
COPY alpine-public.rsa.pub /etc/apk/keys/-6aaf02a2.rsa.pub
RUN printf '%s\n' https://dl-cdn.alpinelinux.org/alpine/v3.24/main https://dl-cdn.alpinelinux.org/alpine/v3.24/community https://auzix.auzietek.com/alpine/repo/v3.24 > /etc/apk/repositories && apk add --no-cache alpine-sdk sudo python3 py3-fonttools efl-dev gstreamer-dev
