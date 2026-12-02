# libpeas 1.36.0-3 cross-build adaptation
- Closure check (desktop `ae619968` + midori): libpeas -> `libgladeui-dev` -> glade -> gjs -> mozjs128 -> rustc (heavy). The Python 3 loader also needs `python3-gi`/`python-gi-dev` for the host, so pygobject would have to be cross-built.
- Midori 9.0 plugins are Vala/C. Neither the Glade designer catalog nor the Python plugin loader is used.
- Upstream makes the catalog optional (`meson.build:257`: off when gladeui is not found). `-Dglade_catalog=false -Dpython3=false`, drop the build-deps, and drop `libpython3loader.so` and `usr/share/glade/catalogs` from the install lists.
- Verified offline: closure 33/33 OK, 0 conflicts. Completion debt: ports built gjs/libgjs0g for powerpc, so restore the Python loader and Glade catalog once pygobject and the mozjs (rust-spe) route are built.
