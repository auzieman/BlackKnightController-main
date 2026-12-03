# vte2.91 0.80.1-1 cross-build adaptation
- t-mate-core: mate-terminal needs libvte-2.91-dev. vte2.91 builds GTK3 and GTK4 flavours, and GTK4 pulls gtk4 -> vulkan-loader (the webkit2gtk tail).
- GTK3 only: `-Dgtk4=false`; drop libgtk-4-dev and the libvte-2.91-gtk4-0/-dev/-doc and gir1.2-vte-3.91 packages; `rm -f` for the gtk4 test binary. libvte-2.91-common is already Multi-Arch: foreign. Debt: the GTK4 flavour.
- t-mate-core `00816bd8`: the udeb flavour configure failed with `Dependency "gtk4" not found`. `CONFFLAGS_udeb` never sets `-Dgtk4`, and the meson default is true. Added `-Dgtk4=false` there too.
