#!/bin/sh
set -eu
# Build-host tooling only; this does not change the produced image.
if ! command -v pigz >/dev/null 2>&1; then
    DEBIAN_FRONTEND=noninteractive apt-get install -y pigz
fi
pigz --version
