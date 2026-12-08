# babl
babl's meson.build disables GObject Introspection (`enable-gir=auto`) during cross-builds, causing `dh_install` to fail on `Babl-0.1.gir`, `usr/share/vala`, and `girepository-1.0`. Pass `-Denable-gir=true` so our qemu-wrapped `g-ir-scanner` (`debcrossgen-gi.sh`) builds the GIR and VAPI files cleanly.
