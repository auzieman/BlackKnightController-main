#!/bin/sh
# Tabor: meson's debcrossgen plus gobject-introspection's cross tools (see meson_gi_cross.py).
set -e
/usr/share/meson/debcrossgen.distrib "$@"
out=
for arg in "$@"; do case "$arg" in -o?*) out=${arg#-o} ;; esac; done
host=${DEB_HOST_GNU_TYPE:-$(dpkg-architecture -qDEB_HOST_GNU_TYPE)}
gi=/usr/share/meson/cross/$host-gobject-introspection.ini
if [ -n "$out" ] && [ -f "$gi" ] && ! grep -q '^g-ir-scanner' "$out"; then
  tools=$(mktemp)
  sed -n '/^\[binaries\]/,/^\[/{/^[a-z]/p}' "$gi" > "$tools"
  sed -i "/^\[binaries\]/r $tools" "$out"
  rm -f "$tools"
fi
