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
# cross-exe-wrapper (qemu-spe, e500v2) is in the build world: declare it, or meson.can_run_host_binaries()
# stays false and features gated on it (librsvg introspection/vala, desktop 96a55618) cannot be enabled
wrap=/usr/bin/$host-cross-exe-wrapper
if [ -n "$out" ] && [ -x "$wrap" ] && ! grep -q '^exe_wrapper' "$out"; then
  sed -i "/^\[binaries\]/a exe_wrapper = '$wrap'" "$out"
fi
